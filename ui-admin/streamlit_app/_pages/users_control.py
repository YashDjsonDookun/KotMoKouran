"""Multi-user overview: registered accounts, search/QoL, and operator CRUD."""

from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

import streamlit as st

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.core.db import get_db_path  # noqa: E402
from app.core.districts import (  # noqa: E402
    MAX_PREFERRED_DISTRICTS,
    MU_DISTRICTS,
    normalize_preferred_districts,
)
from app.core.security import hash_password  # noqa: E402


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(get_db_path()))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _districts_label(raw: str | None) -> str:
    if not raw or not str(raw).strip():
        return "—"
    try:
        data = json.loads(raw)
        if isinstance(data, list) and data:
            return ", ".join(str(x) for x in data[:8]) + ("…" if len(data) > 8 else "")
        return "—"
    except json.JSONDecodeError:
        return str(raw)[:80]


def _validate_password(plain: str) -> str | None:
    s = get_settings()
    if len(plain) < s.auth.password_min_length:
        return f"Password must be at least {s.auth.password_min_length} characters"
    if not re.search(r"[A-Za-z]", plain) or not re.search(r"\d", plain):
        return "Password must include at least one letter and one number"
    return None


def _fetch_user_directory_rows(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT
            u.user_id,
            u.email,
            u.created_at,
            u.preferred_districts,
            (SELECT COUNT(*) FROM saved_addresses sa
             WHERE sa.user_id = u.user_id AND sa.active = 1) AS active_addresses,
            (SELECT COUNT(*) FROM saved_addresses sa
             WHERE sa.user_id = u.user_id) AS addresses_total,
            (SELECT COUNT(*) FROM alert_subscriptions s
             WHERE s.user_id = u.user_id AND s.enabled = 1) AS subs_on,
            (SELECT COUNT(*) FROM alert_subscriptions s
             WHERE s.user_id = u.user_id) AS subs_total,
            (SELECT COUNT(*) FROM watched_events w
             WHERE w.user_id = u.user_id) AS watches
        FROM users u
        """
    ).fetchall()


def _as_count(value: object) -> int:
    """SQLite COUNT values may be int, str, or None depending on driver/settings."""
    if value is None:
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _filter_sort_directory(
    rows: list[sqlite3.Row],
    search: str,
    sort_by: str,
    only_with_addresses: bool,
    only_with_watches: bool,
    only_with_subs: bool,
) -> list[sqlite3.Row]:
    out = list(rows)
    q = (search or "").strip().lower()
    if q:

        def matches(r: sqlite3.Row) -> bool:
            email = str(r["email"] or "").lower()
            uid = str(r["user_id"] or "").lower()
            return q in email or q in uid

        out = [r for r in out if matches(r)]
    if only_with_addresses:
        out = [r for r in out if _as_count(r["addresses_total"]) > 0]
    if only_with_watches:
        out = [r for r in out if _as_count(r["watches"]) > 0]
    if only_with_subs:
        out = [r for r in out if _as_count(r["subs_total"]) > 0]

    if sort_by == "created_desc":
        out.sort(key=lambda r: r["created_at"] or "", reverse=True)
    elif sort_by == "created_asc":
        out.sort(key=lambda r: r["created_at"] or "")
    elif sort_by == "email":
        out.sort(key=lambda r: (r["email"] or "").lower())
    elif sort_by == "active_addr_desc":
        out.sort(key=lambda r: -_as_count(r["active_addresses"]))
    elif sort_by == "watches_desc":
        out.sort(key=lambda r: -_as_count(r["watches"]))
    return out


def _directory_to_csv(table: list[dict]) -> str:
    buf = io.StringIO()
    if not table:
        return ""
    fieldnames = list(table[0].keys())
    w = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    w.writeheader()
    w.writerows(table)
    return buf.getvalue()


def _delete_user_cascade(conn: sqlite3.Connection, user_id: str) -> None:
    conn.execute(
        "DELETE FROM alert_deliveries WHERE subscription_id IN "
        "(SELECT subscription_id FROM alert_subscriptions WHERE user_id = ?)",
        (user_id,),
    )
    conn.execute("DELETE FROM alert_subscriptions WHERE user_id = ?", (user_id,))
    conn.execute(
        "DELETE FROM address_matches WHERE address_id IN "
        "(SELECT address_id FROM saved_addresses WHERE user_id = ?)",
        (user_id,),
    )
    conn.execute("DELETE FROM saved_addresses WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM watch_notification_log WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM watched_events WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))


def _orphan_user_ids(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT user_id, src, cnt FROM (
            SELECT user_id, 'saved_addresses' AS src, COUNT(*) AS cnt
            FROM saved_addresses
            GROUP BY user_id
            UNION ALL
            SELECT user_id, 'alert_subscriptions' AS src, COUNT(*) AS cnt
            FROM alert_subscriptions
            GROUP BY user_id
            UNION ALL
            SELECT user_id, 'watched_events' AS src, COUNT(*) AS cnt
            FROM watched_events
            GROUP BY user_id
        ) x
        WHERE user_id NOT IN (SELECT user_id FROM users)
        ORDER BY user_id, src
        """
    ).fetchall()


def _filter_rows_by_text(rows: list[sqlite3.Row], needle: str) -> list[sqlite3.Row]:
    q = (needle or "").strip().lower()
    if not q:
        return rows
    out = []
    for r in rows:
        blob = " ".join(str(v) for v in dict(r).values()).lower()
        if q in blob:
            out.append(r)
    return out


def render() -> None:
    st.header("Users & accounts")
    st.caption(
        "Control panel for **multi-user** PWA and API: registered accounts (JWT auth), "
        "saved places, watches, and subscriptions. Password hashes are never shown."
    )

    db_path = get_db_path()
    if not db_path.exists():
        st.warning("Database not initialised.")
        return

    conn = _get_conn()
    try:
        n_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        n_addrs_user = conn.execute(
            "SELECT COUNT(*) FROM saved_addresses sa "
            "WHERE EXISTS (SELECT 1 FROM users u WHERE u.user_id = sa.user_id)"
        ).fetchone()[0]
        n_watches = conn.execute("SELECT COUNT(*) FROM watched_events").fetchone()[0]
        n_subs = conn.execute("SELECT COUNT(*) FROM alert_subscriptions").fetchone()[0]
        n_subs_on = conn.execute(
            "SELECT COUNT(*) FROM alert_subscriptions WHERE enabled = 1"
        ).fetchone()[0]

        m1, m2, m3, m4, m5, m6 = st.columns([1, 1, 1, 1, 1, 1])
        m1.metric("Registered users", n_users)
        m2.metric("Saved addresses (linked)", n_addrs_user)
        m3.metric("Outage watches", n_watches)
        m4.metric("Alert subscriptions", n_subs)
        m5.metric("Subscriptions enabled", n_subs_on)
        if m6.button("Refresh data", use_container_width=True, key="users_refresh"):
            st.rerun()

        st.markdown("---")
        # Keep directory controls outside st.tabs so widgets always run on the same rerun as the
        # filtered table (Streamlit tab/lifecycle quirks can otherwise desync inputs from output).
        st.subheader("User directory")
        raw_dir_rows = _fetch_user_directory_rows(conn)

        f1, f2, f3 = st.columns([2, 1, 1])
        with f1:
            search = st.text_input(
                "Search",
                placeholder="Email or user id…",
                key="dir_search",
                help="Case-insensitive substring match on email and user_id.",
            )
        with f2:
            sort_by = st.selectbox(
                "Sort by",
                options=[
                    "created_desc",
                    "created_asc",
                    "email",
                    "active_addr_desc",
                    "watches_desc",
                ],
                format_func=lambda x: {
                    "created_desc": "Newest first",
                    "created_asc": "Oldest first",
                    "email": "Email A–Z",
                    "active_addr_desc": "Most active addresses",
                    "watches_desc": "Most watches",
                }[x],
                key="dir_sort",
            )
        with f3:
            st.caption("Filters")
            only_addr = st.checkbox("Has addresses", key="dir_f_addr")
            only_watch = st.checkbox("Has watches", key="dir_f_watch")
            only_sub = st.checkbox("Has subscriptions", key="dir_f_sub")

        filtered = _filter_sort_directory(
            raw_dir_rows,
            search,
            sort_by,
            only_addr,
            only_watch,
            only_sub,
        )
        st.caption(f"Showing **{len(filtered)}** of **{len(raw_dir_rows)}** users.")

        if not raw_dir_rows:
            st.info(
                "No registered users yet. Accounts are created via the PWA, "
                "`POST /auth/register`, or **User detail & actions** → Create account."
            )
        elif not filtered:
            st.warning("No users match your search and filters.")
        else:
            table = []
            for r in filtered:
                d = dict(r)
                d["districts"] = _districts_label(d.pop("preferred_districts", None))
                d.pop("password_hash", None)
                table.append(d)
            csv_data = _directory_to_csv(table)
            st.download_button(
                label="Download CSV (filtered)",
                data=csv_data,
                file_name="kotmokouran_users_directory.csv",
                mime="text/csv",
                key="dir_csv_dl",
            )
            st.dataframe(
                table,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "user_id": st.column_config.TextColumn("User ID", width="small"),
                    "email": st.column_config.TextColumn("Email"),
                    "created_at": st.column_config.TextColumn("Created (UTC)"),
                    "districts": st.column_config.TextColumn("Preferred districts"),
                    "active_addresses": st.column_config.NumberColumn(
                        "Active addr.", format="%d"
                    ),
                    "addresses_total": st.column_config.NumberColumn(
                        "Addr. total", format="%d"
                    ),
                    "subs_on": st.column_config.NumberColumn("Subs on", format="%d"),
                    "subs_total": st.column_config.NumberColumn("Subs total", format="%d"),
                    "watches": st.column_config.NumberColumn("Watches", format="%d"),
                },
            )

        st.markdown("---")
        tab_detail, tab_health = st.tabs(
            ["User detail & actions", "Data health"],
        )

        with tab_detail:
            with st.expander("Create account", expanded=(n_users == 0)):
                st.caption("Same rules as `POST /auth/register` (Argon2 hash stored).")
                with st.form("create_user"):
                    ce = st.text_input("Email", key="cu_email")
                    cp1 = st.text_input("Password", type="password", key="cu_p1")
                    cp2 = st.text_input("Confirm password", type="password", key="cu_p2")
                    create_submitted = st.form_submit_button("Create user", type="primary")
                if create_submitted:
                    if not ce.strip():
                        st.error("Email is required.")
                    elif cp1 != cp2:
                        st.error("Passwords do not match.")
                    else:
                        err = _validate_password(cp1)
                        if err:
                            st.error(err)
                        else:
                            email_norm = ce.lower().strip()
                            new_uid = uuid.uuid4().hex[:16]
                            now = datetime.now(UTC).isoformat()
                            try:
                                conn.execute(
                                    """INSERT INTO users
                                       (user_id, email, password_hash, created_at,
                                        preferred_districts)
                                       VALUES (?, ?, ?, ?, '[]')""",
                                    (
                                        new_uid,
                                        email_norm,
                                        hash_password(cp1),
                                        now,
                                    ),
                                )
                                conn.commit()
                                st.success(f"Created **{email_norm}** (`{new_uid}`).")
                                st.rerun()
                            except sqlite3.IntegrityError:
                                st.error("That email is already registered.")

            st.markdown("---")
            pick_search = st.text_input(
                "Filter account list",
                placeholder="Type to narrow email / user id…",
                key="pick_search",
            )
            user_rows = conn.execute(
                "SELECT user_id, email, created_at, preferred_districts FROM users ORDER BY email"
            ).fetchall()
            if not user_rows:
                st.info("No users to inspect yet. Use **Create account** above.")
            else:
                pq = (pick_search or "").strip().lower()
                candidates = [
                    r
                    for r in user_rows
                    if not pq
                    or pq in (r["email"] or "").lower()
                    or pq in (r["user_id"] or "").lower()
                ]
                if not candidates:
                    st.warning("No accounts match the filter.")
                else:
                    options = {f"{r['email']} ({r['user_id']})": r["user_id"] for r in candidates}
                    choice = st.selectbox(
                        "Select account",
                        list(options.keys()),
                        key="user_pick",
                    )
                    uid = options[choice]
                    u = conn.execute(
                        "SELECT user_id, email, created_at, preferred_districts FROM users "
                        "WHERE user_id = ?",
                        (uid,),
                    ).fetchone()
                    if u is None:
                        st.error("User row missing (refresh and try again).")
                    else:
                        c1, c2 = st.columns(2)
                        c1.markdown(f"**Email:** {u['email']}")
                        c2.markdown(f"**User ID:** `{u['user_id']}`")
                        st.markdown(f"**Created:** {u['created_at']}")
                        dist = _districts_label(u["preferred_districts"])
                        st.markdown(f"**Preferred districts:** {dist}")

                        with st.expander("Edit preferred districts", expanded=False):
                            try:
                                current = json.loads(u["preferred_districts"] or "[]")
                                if not isinstance(current, list):
                                    current = []
                            except json.JSONDecodeError:
                                current = []
                            picked = st.multiselect(
                                f"Districts (max {MAX_PREFERRED_DISTRICTS})",
                                options=list(MU_DISTRICTS),
                                default=[x for x in current if x in MU_DISTRICTS][
                                    :MAX_PREFERRED_DISTRICTS
                                ],
                                max_selections=MAX_PREFERRED_DISTRICTS,
                                key=f"dist_pick_{uid}",
                            )
                            if st.button("Save districts", key=f"dist_save_{uid}"):
                                norm = normalize_preferred_districts(list(picked))
                                conn.execute(
                                    "UPDATE users SET preferred_districts = ? WHERE user_id = ?",
                                    (json.dumps(norm), uid),
                                )
                                conn.commit()
                                st.success("Districts updated.")
                                st.rerun()

                        with st.expander("Reset password", expanded=False):
                            st.warning("User must use this new password on next login.")
                            with st.form(f"reset_pw_{uid}"):
                                rp1 = st.text_input(
                                    "New password",
                                    type="password",
                                    key=f"rp1_{uid}",
                                )
                                rp2 = st.text_input(
                                    "Confirm new password",
                                    type="password",
                                    key=f"rp2_{uid}",
                                )
                                pw_submitted = st.form_submit_button(
                                    "Update password", type="primary"
                                )
                            if pw_submitted:
                                if rp1 != rp2:
                                    st.error("Passwords do not match.")
                                else:
                                    err = _validate_password(rp1)
                                    if err:
                                        st.error(err)
                                    else:
                                        conn.execute(
                                            "UPDATE users SET password_hash = ? WHERE user_id = ?",
                                            (hash_password(rp1), uid),
                                        )
                                        conn.commit()
                                        st.success("Password hash updated.")
                                        st.rerun()

                        row_filter = st.text_input(
                            "Filter tables below (any column)",
                            placeholder="Substring…",
                            key=f"subfilter_{uid}",
                        )

                        st.subheader("Saved addresses")
                        addrs = conn.execute(
                            """SELECT address_id, label, district, locality, active, created_at
                               FROM saved_addresses WHERE user_id = ? ORDER BY created_at DESC""",
                            (uid,),
                        ).fetchall()
                        addrs = _filter_rows_by_text(addrs, row_filter)
                        if addrs:
                            st.dataframe(
                                [dict(a) for a in addrs],
                                use_container_width=True,
                                hide_index=True,
                            )
                        else:
                            st.caption("None (or no match).")

                        st.subheader("Watches")
                        watches = conn.execute(
                            """SELECT w.watch_id, w.event_id, w.created_at,
                                      e.district, e.locality, e.status
                               FROM watched_events w
                               LEFT JOIN outage_events e ON e.event_id = w.event_id
                               WHERE w.user_id = ? ORDER BY w.created_at DESC""",
                            (uid,),
                        ).fetchall()
                        watches = _filter_rows_by_text(watches, row_filter)
                        if watches:
                            st.dataframe(
                                [dict(w) for w in watches],
                                use_container_width=True,
                                hide_index=True,
                            )
                        else:
                            st.caption("None (or no match).")

                        st.subheader("Alert subscriptions")
                        subs = conn.execute(
                            """
                            SELECT subscription_id, address_id, channel, recipient, enabled,
                                   created_at
                            FROM alert_subscriptions
                            WHERE user_id = ? ORDER BY created_at DESC
                            """,
                            (uid,),
                        ).fetchall()
                        subs = _filter_rows_by_text(subs, row_filter)
                        if subs:
                            st.dataframe(
                                [dict(row) for row in subs],
                                use_container_width=True,
                                hide_index=True,
                            )
                        else:
                            st.caption("None (or no match).")

                        with st.expander("Delete account (irreversible)", expanded=False):
                            st.error(
                                "Removes this user and **all** their saved addresses, matches, "
                                "subscriptions, deliveries, watches, and watch log rows."
                            )
                            confirm = st.text_input(
                                f"Type the email `{u['email']}` to confirm",
                                key=f"del_confirm_{uid}",
                            )
                            if st.button(
                                "Delete this user", type="primary", key=f"del_btn_{uid}"
                            ):
                                if confirm.strip().lower() != (u["email"] or "").lower():
                                    st.error("Confirmation does not match email.")
                                else:
                                    _delete_user_cascade(conn, uid)
                                    conn.commit()
                                    st.success("User and related rows removed.")
                                    st.rerun()

        with tab_health:
            st.markdown(
                "Rows keyed by a **`user_id` that is not in `users`** usually mean legacy data "
                "from before per-account auth (e.g. `default`) or manual inserts."
            )
            oh_search = st.text_input(
                "Search orphan user_id",
                key="orphan_search",
            )
            all_orphans = _orphan_user_ids(conn)
            oq = (oh_search or "").strip().lower()
            orphans = all_orphans
            if oq:
                orphans = [r for r in all_orphans if oq in (r["user_id"] or "").lower()]
            if not all_orphans:
                st.success(
                    "No orphan `user_id` in saved_addresses, subscriptions, or watches."
                )
            elif not orphans:
                st.info("No orphan rows match the search.")
            else:
                n = len(orphans)
                st.warning(
                    f"Found **{n}** orphan row group(s). "
                    "Consider migrating or re-saving under real accounts."
                )
                st.dataframe(
                    [dict(r) for r in orphans],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "user_id": st.column_config.TextColumn("user_id"),
                        "src": st.column_config.TextColumn("Table"),
                        "cnt": st.column_config.NumberColumn("Rows", format="%d"),
                    },
                )

        st.markdown("---")
        with st.expander("Operator notes — what else belongs in this panel?"):
            st.markdown(
                """
**Already here:** search/sort/filter, CSV export, create user, edit districts, reset password, \
delete user (cascade), orphan detection.

**Repo roadmap (auth / email):** `docs/planning/auth-and-account-roadmap.md` — \
self-service forgot password, email verification, refresh tokens, etc.

**Often useful next (not implemented):**

- **Read-only audit / activity:** last login (needs a `last_login_at` column or auth middleware), \
API call counts (needs logging).
- **Subscriptions & addresses CRUD:** enable/disable subscription, soft-delete address from here \
(aligns with existing **Saved Addresses** admin page but scoped per user).
- **Email / notifications:** queue of pending digest or failed `alert_deliveries` with retry \
(links to **Alert History**).
- **Moderation:** lock or verify email \
(`account_flags` / `email_verified` when you add flows).
- **System health strip:** DB size, WAL, last pipeline run, scheduler lag \
(partially on **Dashboard** / **Jobs**).

Prefer small, explicit actions with confirmation over bulk silent edits; \
log destructive ops if you add compliance requirements later.
                """
            )

    finally:
        conn.close()

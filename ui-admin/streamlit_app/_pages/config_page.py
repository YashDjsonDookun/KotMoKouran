import csv
import sys
from pathlib import Path

import streamlit as st
import yaml

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_PROJECT_ROOT))

_CONFIGS_DIR = _PROJECT_ROOT / "configs"

_CSV_FILES = [
    ("sources.csv", "Data source definitions"),
    ("schedules.csv", "Scheduler job definitions"),
    ("district_aliases.csv", "District name aliases for normalisation"),
    ("locality_aliases.csv", "Locality name aliases for normalisation"),
    ("matching_rules.csv", "Address matching / street abbreviation rules"),
    ("notification_channels.csv", "Notification channel configuration"),
]


def _load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _save_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def render():
    st.header("Configuration")

    tab_yaml, *tab_csvs = st.tabs(
        ["app.yaml"] + [name for name, _ in _CSV_FILES]
    )

    with tab_yaml:
        st.subheader("app.yaml")
        config_path = _CONFIGS_DIR / "app.yaml"
        if config_path.exists():
            raw = config_path.read_text(encoding="utf-8")
            edited = st.text_area(
                "Edit app.yaml",
                value=raw,
                height=400,
                key="yaml_editor",
            )
            if st.button("Save app.yaml", type="primary"):
                try:
                    yaml.safe_load(edited)
                    config_path.write_text(edited, encoding="utf-8")
                    st.success("app.yaml saved successfully.")
                    from app.core.config import reset_settings
                    reset_settings()
                except yaml.YAMLError as e:
                    st.error(f"Invalid YAML — not saved:\n```\n{e}\n```")
        else:
            st.warning("app.yaml not found.")

    for tab, (filename, description) in zip(tab_csvs, _CSV_FILES):
        with tab:
            st.subheader(filename)
            st.caption(description)

            csv_path = _CONFIGS_DIR / filename
            rows = _load_csv(csv_path)

            if rows:
                edited_df = st.data_editor(
                    rows,
                    use_container_width=True,
                    num_rows="dynamic",
                    key=f"editor_{filename}",
                )

                if st.button(f"Save {filename}", key=f"save_{filename}"):
                    try:
                        save_rows = [dict(r) for r in edited_df]
                        _save_csv(csv_path, save_rows)
                        st.success(f"{filename} saved ({len(save_rows)} rows).")
                    except Exception as e:
                        st.error(f"Error saving {filename}: {e}")
            else:
                st.info(f"{filename} is empty or not found.")
                if csv_path.exists():
                    st.code(csv_path.read_text(encoding="utf-8"), language="csv")

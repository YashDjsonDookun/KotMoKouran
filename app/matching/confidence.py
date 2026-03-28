from __future__ import annotations


def format_confidence(score: float) -> str:
    pct = round(score * 100)
    if pct >= 90:
        return f"Very High ({pct}%)"
    elif pct >= 75:
        return f"High ({pct}%)"
    elif pct >= 50:
        return f"Medium ({pct}%)"
    elif pct >= 30:
        return f"Low ({pct}%)"
    return f"Very Low ({pct}%)"


def confidence_color(score: float) -> str:
    if score >= 0.9:
        return "red"
    elif score >= 0.75:
        return "orange"
    elif score >= 0.5:
        return "yellow"
    return "gray"

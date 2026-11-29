from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, PackageLoader, select_autoescape

from .lexicon import COLORS

TABLE_ROWS = 15
CATEGORY_TITLES = {"item": "ITEMS", "color": "COLORS", "material": "MATERIALS", "aesthetic": "AESTHETICS"}


def sparkline(values: list[float], width: int = 88, height: int = 22) -> str:
    if not values or max(values) == 0:
        return f'<svg class="spark" width="{width}" height="{height}" aria-hidden="true"></svg>'
    peak = max(values)
    step = width / max(len(values) - 1, 1)
    points = " ".join(f"{i * step:.1f},{height - 2 - (v / peak) * (height - 4):.1f}" for i, v in enumerate(values))
    return (f'<svg class="spark" width="{width}" height="{height}" viewBox="0 0 {width} {height}" aria-hidden="true">'
            f'<polyline fill="none" stroke="currentColor" stroke-width="1.5" points="{points}"/></svg>')


def _growth_label(growth: float | None) -> str:
    if growth is None:
        return "n/a"
    if growth >= 10:
        return "10x+"
    if growth >= 2:
        return f"{growth:.1f}x"
    return f"{(growth - 1) * 100:+.0f}%"


def _brief(trends: dict[str, list[dict]]) -> list[str]:
    lines = []
    for category, title in CATEGORY_TITLES.items():
        movers = [t["term"] for t in trends.get(category, []) if t["status"] in ("emerging", "rising")][:3]
        if movers:
            lines.append(f"{title.title()} gaining share: {', '.join(movers)}.")
    return lines


def render(snapshot: dict) -> str:
    env = Environment(loader=PackageLoader("trendpredict"), autoescape=select_autoescape(["html", "j2"]))
    env.filters["growth"] = _growth_label
    env.globals["sparkline"] = sparkline
    env.globals["color_hex"] = lambda name: COLORS[name][0] if name in COLORS else "#ccc"
    as_of = datetime.fromisoformat(snapshot["as_of"].rstrip("Z"))
    return env.get_template("index.html.j2").render(
        s=snapshot,
        as_of=as_of,
        tables=[(title, snapshot["trends"].get(cat, [])[:TABLE_ROWS], cat) for cat, title in CATEGORY_TITLES.items()],
        brief=_brief(snapshot["trends"]),
    )


def write_site(snapshot: dict, path: Path) -> Path:
    path.write_text(render(snapshot), encoding="utf-8")
    return path

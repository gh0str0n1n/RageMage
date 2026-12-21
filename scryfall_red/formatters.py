"""Render ranked results as text, CSV, JSON or HTML.

Every formatter takes (rows_by_type, meta) and returns a string:
  rows_by_type  {card_type: [row, ...]} as built by to_rows()
  meta          {"updated_at": str, "downloaded": bool}
"""

import csv
import html
import io
import json

ROW_FIELDS = [
    "type",
    "position",
    "edhrec_rank",
    "name",
    "mana_cost",
    "type_line",
    "scryfall_uri",
    "image_url",
]


def _front_face(card):
    return (card.get("card_faces") or [{}])[0]


def _mana_cost(card):
    # Double-faced cards have no top-level mana_cost; use the front face's.
    return card.get("mana_cost") or _front_face(card).get("mana_cost", "")


def _image_url(card):
    images = card.get("image_uris") or _front_face(card).get("image_uris") or {}
    return images.get("normal", "")


def to_rows(results):
    """Turn ranker output {type: [card, ...]} into {type: [row dict, ...]}."""
    return {
        card_type: [
            {
                "type": card_type,
                "position": i,
                "edhrec_rank": card["edhrec_rank"],
                "name": card["name"],
                "mana_cost": _mana_cost(card),
                "type_line": card.get("type_line", ""),
                "scryfall_uri": card.get("scryfall_uri", ""),
                "image_url": _image_url(card),
            }
            for i, card in enumerate(cards, 1)
        ]
        for card_type, cards in results.items()
    }


def _status(meta):
    state = "downloaded new data" if meta["downloaded"] else "local data already current"
    return f"Scryfall Oracle Cards updated {meta['updated_at']} ({state})"


def render_text(rows_by_type, meta):
    lines = [_status(meta), ""]
    for card_type, rows in rows_by_type.items():
        lines.append(f"== {card_type} ==")
        if not rows:
            lines.append("  (no ranked mono-red cards)")
        for r in rows:
            lines.append(f"  {r['position']:>2}. #{r['edhrec_rank']:<6} {r['name']}  {r['mana_cost']}")
        lines.append("")
    return "\n".join(lines) + "\n"


def render_csv(rows_by_type, meta):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=ROW_FIELDS)
    writer.writeheader()
    for rows in rows_by_type.values():
        writer.writerows(rows)
    return buf.getvalue()


def render_json(rows_by_type, meta):
    data = {
        "updated_at": meta["updated_at"],
        "types": {
            card_type: [{k: v for k, v in r.items() if k != "type"} for r in rows]
            for card_type, rows in rows_by_type.items()
        },
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


HTML_STYLE = """
:root { color-scheme: light dark; --accent: #c0392b; --muted: #888; --line: #8884; }
body { font: 15px/1.45 system-ui, -apple-system, sans-serif; max-width: 1100px; margin: 2rem auto; padding: 0 1rem; }
h1 { margin-bottom: .2rem; }
.meta { color: var(--muted); margin-top: 0; }
nav { margin: 1rem 0 2rem; display: flex; flex-wrap: wrap; gap: .4rem 1rem; }
nav a { color: var(--accent); }
h2 { border-bottom: 2px solid var(--accent); padding-bottom: .2rem; margin-top: 2.5rem; }
ol { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 1rem; }
li { border: 1px solid var(--line); border-radius: 8px; padding: .5rem; }
li img { width: 100%; border-radius: 4.75% / 3.5%; display: block; margin-bottom: .4rem; }
li a { color: inherit; text-decoration: none; font-weight: 600; }
li a:hover { text-decoration: underline; }
.rank { color: var(--muted); font-size: .85em; font-variant-numeric: tabular-nums; }
.cost { font-family: ui-monospace, monospace; font-size: .85em; }
.empty { color: var(--muted); font-style: italic; }
"""


def _html_card(r):
    e = html.escape
    img = f'<img src="{e(r["image_url"])}" alt="" loading="lazy">' if r["image_url"] else ""
    return (
        f'<li><a href="{e(r["scryfall_uri"])}">{img}{e(r["name"])}</a><br>'
        f'<span class="rank">{r["position"]}. EDHREC #{r["edhrec_rank"]}</span> '
        f'<span class="cost">{e(r["mana_cost"])}</span></li>'
    )


def render_html(rows_by_type, meta):
    e = html.escape
    nav = " ".join(f'<a href="#{e(t)}">{e(t)}</a>' for t in rows_by_type)
    sections = []
    for card_type, rows in rows_by_type.items():
        body = (
            "<ol>" + "".join(_html_card(r) for r in rows) + "</ol>"
            if rows
            else '<p class="empty">No ranked mono-red cards.</p>'
        )
        sections.append(f'<section id="{e(card_type)}"><h2>{e(card_type)}</h2>{body}</section>')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Top mono-red cards by type</title>
<style>{HTML_STYLE}</style>
</head>
<body>
<h1>Top mono-red cards by type</h1>
<p class="meta">Ranked by EDHREC rank. Scryfall Oracle Cards data updated {e(meta["updated_at"])}.</p>
<nav>{nav}</nav>
{"".join(sections)}
</body>
</html>
"""


FORMATTERS = {
    "text": render_text,
    "csv": render_csv,
    "json": render_json,
    "html": render_html,
}

EXTENSIONS = {".txt": "text", ".csv": "csv", ".json": "json", ".html": "html", ".htm": "html"}

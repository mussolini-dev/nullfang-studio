"""Reads projects.json, draws the progress cards and updates both READMEs.

Runs by itself on GitHub every time projects.json changes.
To run it on your computer: python scripts/progress.py
"""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FANGS = 24

TEXT = {
    "README.md": {
        "empty": "No translations announced yet. The first one will show up here.",
        "translated": "Translated", "reviewed": "Reviewed", "details": "Progress by route",
        "head": "| Route | Translated | Reviewed |",
        "game": "Original game", "download": "Download the patch",
        "alt": "{t}% translated, {r}% reviewed",
    },
    "README.pt-BR.md": {
        "empty": "Nenhuma tradução anunciada ainda. A primeira vai aparecer aqui.",
        "translated": "Traduzido", "reviewed": "Revisado", "details": "Progresso por rota",
        "head": "| Rota | Tradução | Revisão |",
        "game": "Jogo original", "download": "Baixar o patch",
        "alt": "{t}% traduzido, {r}% revisado",
    },
}


def percent(done, total):
    return min(100, done * 100 // total) if total else 0


def fangs(y, value):
    """One row of fangs. The bitten part is orange."""
    lit = value * FANGS // 100
    if value and not lit:
        lit = 1
    row = ""
    for i in range(FANGS):
        x = 230 + i * 30
        color = "#FF3B1F" if i < lit else "#2A2530"
        row += f'<path fill="{color}" d="M{x} {y}h26l-13 34z"/>'
    return row


def card(title, translated, reviewed, text):
    font = 'font-family="Impact,\'Arial Narrow\',Arial,sans-serif"'
    label = 'font-family="Arial,sans-serif" font-weight="700" fill="#F1EDE6"'
    alt = escape(text["alt"].format(t=translated, r=reviewed), quote=True)
    rows = ""
    for y, name, value in ((116, text["translated"], translated), (176, text["reviewed"], reviewed)):
        rows += (f'<text x="40" y="{y + 25}" {label} font-size="24">{name}</text>{fangs(y, value)}'
                 f'<text x="1060" y="{y + 26}" {label} font-size="26" text-anchor="end">{value}%</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 246" role="img" aria-label="{alt}">'
            f'<path fill="#0B090C" d="M0 0h1100v246H0z"/><path fill="#FF3B1F" d="M0 0h1100v8H0z"/>'
            f'<text x="40" y="78" {font} font-size="46" fill="#F1EDE6">{escape(title)}</text>{rows}</svg>\n')


def section(project, readme, text):
    routes = project["routes"]
    lines = sum(r["lines"] for r in routes)
    translated = percent(sum(r["translated"] for r in routes), lines)
    reviewed = percent(sum(r["reviewed"] for r in routes), lines)
    lang = "pt" if "pt-BR" in readme else "en"
    image = f'assets/progress/{project["id"]}-{lang}.svg'
    (ROOT / image).write_text(card(project["title"], translated, reviewed, text), encoding="utf-8")

    alt = escape(f'{project["title"]}: ' + text["alt"].format(t=translated, r=reviewed), quote=True)
    out = [f'### {project["title"]}', "", f'<img width="100%" alt="{alt}" src="./{image}">', ""]
    links = [f'[{text[key]}]({project[key]})' for key in ("game", "download") if project.get(key)]
    if links:
        out += [" · ".join(links), ""]
    out += ["<details>", f'<summary>{text["details"]}</summary>', "", text["head"], "| :-- | --: | --: |"]
    for r in routes:
        cells = [f'{r[k]:,} / {r["lines"]:,} ({percent(r[k], r["lines"])}%)' for k in ("translated", "reviewed")]
        if lang == "pt":
            cells = [c.replace(",", ".") for c in cells]
        out.append(f'| {r["name"]} | {cells[0]} | {cells[1]} |')
    return "\n".join(out + ["", "</details>"])


def main():
    projects = json.loads((ROOT / "projects.json").read_text(encoding="utf-8"))["projects"]
    folder = ROOT / "assets" / "progress"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.svg"):
        old.unlink()
    for readme, text in TEXT.items():
        path = ROOT / readme
        body = "\n\n".join(section(p, readme, text) for p in projects) or text["empty"]
        new, found = re.subn(r"(<!-- PROJECTS -->).*?(<!-- /PROJECTS -->)",
                             lambda m: f"{m[1]}\n\n{body}\n\n{m[2]}",
                             path.read_text(encoding="utf-8"), flags=re.S)
        if not found:
            raise SystemExit(f"{readme}: PROJECTS markers not found")
        path.write_text(new, encoding="utf-8")


if __name__ == "__main__":
    main()

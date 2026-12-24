"""Reads projects.json, draws the progress cards and updates both READMEs.

Runs by itself on GitHub every time projects.json changes.
To run it on your computer: python scripts/progress.py
"""
import json
import re
import unicodedata
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Outlines of the Anton font (SIL Open Font License), so titles look the same everywhere
GLYPHS = json.loads((ROOT / "scripts" / "anton.json").read_text(encoding="utf-8"))
VOID, BITE, BONE, ASH, MUTED = "#0B090C", "#FF3B1F", "#F1EDE6", "#2A2530", "#A79FAE"
W, PAD = 900, 40
MARK = "M0 0H60L130 120 150-50 200 200H140L70 80 50 250Z"

TEXT = {
    "README.md": {
        "lang": "en",
        "empty": "No translations announced yet. The first one will show up here.",
        "translated": "Translated", "reviewed": "Reviewed",
        "lines": "lines in total", "unit": "lines", "by": "by", "ready": "routes translated",
        "status": ["Not started", "Translating", "Waiting for review", "In review", "Finished", "Translated"],
        "details": "Every route, part by part", "part": "Part", "to_go": "To go", "whole": "Whole route",
        "art": "Images", "art_head": "Type", "source": "Text by", "and": " and ", "credits": "Credits",
        "game": "Get the original game", "download": "Download the patch",
        "version": "Game version {v}", "updated": "Updated on {d}",
        "alt": "{t}% translated", "alt_review": ", {r}% reviewed",
    },
    "README.pt-BR.md": {
        "lang": "pt",
        "empty": "Nenhuma tradução anunciada ainda. A primeira vai aparecer aqui.",
        "translated": "Traduzido", "reviewed": "Revisado",
        "lines": "linhas no total", "unit": "linhas", "by": "por", "ready": "rotas traduzidas",
        "status": ["Não começou", "Traduzindo", "Esperando revisão", "Em revisão", "Pronta", "Traduzida"],
        "details": "Todas as rotas, parte por parte", "part": "Parte", "to_go": "Faltam", "whole": "Rota inteira",
        "art": "Imagens", "art_head": "Tipo", "source": "Texto", "and": " e ", "credits": "Créditos",
        "game": "Pegar o jogo original", "download": "Baixar o patch",
        "version": "Versão {v} do jogo", "updated": "Atualizado em {d}",
        "alt": "{t}% traduzido", "alt_review": ", {r}% revisado",
    },
}
DAYS = {"Monday": "Segunda", "Tuesday": "Terça", "Wednesday": "Quarta", "Thursday": "Quinta",
        "Friday": "Sexta", "Saturday": "Sábado", "Sunday": "Domingo", "Ending": "Final",
        "Act": "Ato", "Mansion": "Mansão", "Images": "Imagens", "Interface": "Interface"}


def percent(done, total):
    return min(100, done * 100 // total) if total else 0


def count(item):
    """(lines, translated, reviewed) of a route: the sum of its parts, if it has any.
    Without "reviewed" in projects.json, reviewed is None and the review is not shown."""
    parts = item.get("parts") or [item]
    lines, translated = (sum(p[k] for p in parts) for k in ("lines", "translated"))
    reviewed = sum(p["reviewed"] for p in parts) if all("reviewed" in p for p in parts) else None
    if max(translated, reviewed or 0) > lines:
        raise SystemExit(f'{item["name"]}: more lines done than the route has')
    return lines, translated, reviewed


def describe(name, lines, translated, reviewed, text):
    out = f"{name}: " + text["alt"].format(t=percent(translated, lines))
    return out if reviewed is None else out + text["alt_review"].format(r=percent(reviewed, lines))


def sources(route, text):
    return text["and"].join(dict.fromkeys(p["source"] for p in route.get("parts", []) if p.get("source")))


def status(lines, translated, reviewed):
    if not translated:
        return 0
    if translated < lines:
        return 1
    if reviewed is None:
        return 5
    return 2 if not reviewed else 3 if reviewed < lines else 4


def number(value, lang):
    return f"{value:,}".replace(",", "." if lang == "pt" else ",")


def local(name, lang):
    if lang == "pt":
        for en, pt in DAYS.items():
            name = re.sub(rf"\b{en}\b", pt, name)
    return name


# ---------- drawing ----------

def glyph(c):
    """Letters with accents use the plain letter."""
    return GLYPHS.get(unicodedata.normalize("NFD", c)[0], GLYPHS["?"])


def width(string, size):
    return sum(glyph(c)[0] for c in string) * size / 500


def title(x, y, string, size, color, end=False):
    if end:
        x -= width(string, size)
    out = ""
    for c in string:
        advance, path = glyph(c)
        if path:
            out += f'<path transform="translate({x:.1f} {y}) scale({size / 500:g})" d="{path}"/>'
        x += advance * size / 500
    return f'<g fill="{color}">{out}</g>'


def label(x, y, string, size=22, color=MUTED, end=False):
    anchor = ' text-anchor="end"' if end else ""
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="Archivo,Arial,Helvetica,sans-serif" '
            f'font-weight="700" font-size="{size}"{anchor}>{escape(string)}</text>')


def line(x, y, w, done, total, color, h=6):
    """A thin progress line."""
    lit = w * done / total if total else 0
    return (f'<path fill="{ASH}" d="M{x} {y}h{w}v{h}h-{w}z"/>'
            + (f'<path fill="{color}" d="M{x} {y}h{lit:.1f}v{h}h-{lit:.1f}z"/>' if done else ""))


def svg(height, alt, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" role="img" '
            f'aria-label="{escape(alt, quote=True)}"><path fill="{VOID}" d="M0 0h{W}v{height}H0z"/>{body}</svg>\n')


def overview(project, totals, ready, text, alt):
    lines, translated, _ = totals
    lang, height, left = text["lang"], 264, 262
    # Studio mark on an orange block with a bitten edge
    body = (f'<path fill="{BITE}" d="M0 0h196' + "".join(f"l{24 if i != 1 else 40} 33l-{24 if i != 1 else 40} 33" for i in range(4))
            + f'H0z"/><path fill="{VOID}" transform="translate(48 82) scale(.5)" d="{MARK}"/>')
    name = project["title"].upper()
    body += title(left, 92, name, min(64, 64 * 330 / max(width(name, 64), 1)), BONE)
    body += title(W - PAD, 92, f"{percent(translated, lines)}%", 64, BITE, end=True)
    body += label(W - PAD - width(f"{percent(translated, lines)}%", 64) - 16, 90, text["translated"].lower(), 22, MUTED, end=True)
    body += line(left, 122, W - PAD - left, translated, lines, BITE)
    stats = [(number(lines, lang), text["lines"]), (f'{ready}/{len(project["routes"])}', text["ready"])]
    if project.get("art"):
        total, done, _ = count({"name": text["art"], "parts": project["art"]})
        stats.append((f"{done}/{total}", text["art"].lower()))
    for x, (value, what) in zip((left, 478, 720), stats):
        body += title(x, 194, value, 40, BONE) + label(x, 226, what, 21)
    return svg(height, alt, body)


def route_card(project, text):
    lang, row, col, gap = text["lang"], 122, 390, 40
    tiles = [(r["name"], count(r), sources(r, text)) for r in project["routes"]]
    alts = [describe(name, *c, text) for name, c, _ in tiles]
    if project.get("art"):
        tiles.append((text["art"], count({"name": text["art"], "parts": project["art"]}), None))
    body = ""
    for i, (name, (lines, translated, reviewed), author) in enumerate(tiles):
        x, y = PAD + i % 2 * (col + gap), 22 + i // 2 * row
        shown = local(name, lang).upper()
        body += title(x, y + 46, shown, 34, BONE)
        body += title(x + col, y + 46, f"{percent(translated, lines)}%", 34, BONE if translated else MUTED, end=True)
        body += line(x, y + 60, col, translated, lines, BITE)
        note = f'{text["by"]} {author}' if author else ""
        if reviewed is not None:
            body += line(x, y + 69, col, reviewed, lines, BONE, 3)
            note = f'{text["reviewed"]}: {percent(reviewed, lines)}%'
        total = number(lines, lang) if translated == lines else f"{number(translated, lang)}/{number(lines, lang)}"
        body += label(x, y + 92, note, 19)
        body += label(x + col, y + 92, total + (f' {text["unit"]}' if author is not None else ""), 19, end=True)
    return svg(22 + (len(tiles) + 1) // 2 * row + 6, ". ".join(alts), body), ". ".join(alts)


# ---------- README ----------

def bar(done, total):
    p = percent(done, total)
    full = max(p // 10, 1 if done else 0)
    return f'{"▰" * full}{"▱" * (10 - full)} {p}%'


def table(head, parts, whole, text):
    lang = text["lang"]
    review = all("reviewed" in p for p in parts)
    source = any(p.get("source") for p in parts)
    out = [f'| {head} | {text["to_go"]} | {text["translated"]} |' + f' {text["reviewed"]} |' * review
           + f' {text["source"]} |' * source, "| :-- | --: | :-- |" + " :-- |" * (review + source)]
    rows = [(local(p["name"], lang), count(p), p.get("source", "")) for p in parts]
    if whole:
        rows.append((f'**{text["whole"]}**', whole, ""))
    for name, (lines, translated, reviewed), author in rows:
        out.append(f"| {name} | {number(lines - translated, lang)} / {number(lines, lang)} | {bar(translated, lines)} |"
                   + (f" {bar(reviewed, lines)} |" if review else "") + f" {author} |" * source)
    return out


def section(project, text):
    lang, counts = text["lang"], [count(r) for r in project["routes"]]
    totals = count({"name": project["title"], "parts": [p for r in project["routes"] for p in r.get("parts") or [r]]})
    ready = sum(c[1] == c[0] for c in counts)
    alt = describe(project["title"], *totals, text)
    base = f'assets/progress/{project["id"]}'
    routes, routes_alt = route_card(project, text)
    (ROOT / f"{base}-{lang}.svg").write_text(overview(project, totals, ready, text, alt), encoding="utf-8")
    (ROOT / f"{base}-routes-{lang}.svg").write_text(routes, encoding="utf-8")

    today = date.today()
    day = today.strftime("%d/%m/%Y") if lang == "pt" else f"{today:%B} {today.day}, {today.year}"
    facts = [f"[{text[key]}]({project[key]})" for key in ("download", "game") if project.get(key)]
    if project.get("version"):
        facts.append(text["version"].format(v=project["version"]))
    facts.append(text["updated"].format(d=day))

    out = [f'### {project["title"]}', "", f'<img width="100%" alt="{escape(alt, quote=True)}" src="./{base}-{lang}.svg">', "",
           " · ".join(facts), "",
           f'<img width="100%" alt="{escape(routes_alt, quote=True)}" src="./{base}-routes-{lang}.svg">', "",
           f'#### {text["details"]}', ""]
    for route, c in zip(project["routes"], counts):
        out += ["<details>", f'<summary><b>{escape(local(route["name"], lang))}</b> · {percent(c[1], c[0])}% · '
                f'{text["status"][status(*c)]}</summary>', "", *table(text["part"], route.get("parts") or [route],
                c if route.get("parts") else None, text), "", "</details>", ""]
    if project.get("art"):
        c = count({"name": text["art"], "parts": project["art"]})
        out += ["<details>", f'<summary><b>{text["art"]}</b> · {percent(c[1], c[0])}%</summary>', "",
                *table(text["art_head"], project["art"], None, text), "", "</details>", ""]
    if project.get("credit"):
        out += [f'#### {text["credits"]}', "", project["credit"][lang]]
    return "\n".join(out).rstrip()


def main():
    projects = json.loads((ROOT / "projects.json").read_text(encoding="utf-8"))["projects"]
    folder = ROOT / "assets" / "progress"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.svg"):
        old.unlink()
    for readme, text in TEXT.items():
        path = ROOT / readme
        body = "\n\n".join(section(p, text) for p in projects) or text["empty"]
        new, found = re.subn(r"(<!-- PROJECTS -->).*?(<!-- /PROJECTS -->)",
                             lambda m: f"{m[1]}\n\n{body}\n\n{m[2]}",
                             path.read_text(encoding="utf-8"), flags=re.S)
        if not found:
            raise SystemExit(f"{readme}: PROJECTS markers not found")
        path.write_text(new, encoding="utf-8")


if __name__ == "__main__":
    main()

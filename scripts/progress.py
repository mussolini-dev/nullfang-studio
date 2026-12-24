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

TEXT = {
    "README.md": {
        "lang": "en",
        "empty": "No translations announced yet. The first one will show up here.",
        "translated": "Translated", "reviewed": "Reviewed",
        "lines": "lines in total", "left": "lines to go", "ready": "routes translated",
        "row": "{done} of {total} lines", "row_left": "{left} to go", "row_done": "all translated",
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
        "lines": "linhas no total", "left": "linhas faltando", "ready": "rotas traduzidas",
        "row": "{done} de {total} linhas", "row_left": "faltam {left}", "row_done": "tudo traduzido",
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


def fangs(x, y, w, h, done, total, color, uid, n=30):
    """A row of fangs, bitten exactly as far as the work has gone."""
    step = w / n
    shape = "".join(f"M{x + i * step:.1f} {y}h{step - 3:.1f}l{-(step - 3) / 2:.1f} {h}z" for i in range(n))
    lit = w * done / total if total else 0
    out = f'<path fill="{ASH}" d="{shape}"/>'
    if done:
        out += (f'<clipPath id="{uid}"><path d="M{x} {y}h{max(lit, step / 2):.1f}v{h}H{x}z"/></clipPath>'
                f'<path fill="{color}" clip-path="url(#{uid})" d="{shape}"/>')
    return out


def svg(height, alt, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" role="img" '
            f'aria-label="{escape(alt, quote=True)}"><path fill="{VOID}" d="M0 0h{W}v{height}H0z"/>{body}</svg>\n')


def overview(project, totals, ready, text, alt):
    lines, translated, reviewed = totals
    lang = text["lang"]
    body = f'<path fill="{BITE}" d="M0 0h{W}v176H0z"/>'
    # The bottom edge of the orange block is a jaw
    body += f'<path fill="{BITE}" d="M0 175' + "".join(f"l22.5 {26 if i % 5 else 48}l22.5 {-26 if i % 5 else -48}" for i in range(20)) + 'z"/>'
    size = min(118, 118 * 520 / max(width(project["title"].upper(), 118), 1))
    body += title(PAD, 146, project["title"].upper(), size, VOID)
    body += title(W - PAD, 146, f"{percent(translated, lines)}%", 118, VOID, end=True)
    bars = [(text["translated"], translated, lines, BITE)]
    if reviewed is not None:
        bars.append((text["reviewed"], reviewed, lines, BONE))
    elif project.get("art"):
        total, done, _ = count({"parts": project["art"]})
        bars.append((f'{text["art"]}: {done}/{total}', done, total, BONE))
    for i, (name, done, total, color) in enumerate(bars):
        y = 284 + i * 98
        body += label(PAD, y, name, 26, BONE) + title(W - PAD, y + 2, f"{percent(done, total)}%", 34, color, end=True)
        body += fangs(PAD, y + 16, W - 2 * PAD, 36, done, total, color, f"o{i}")
    stats = ((number(lines, lang), text["lines"]), (number(lines - translated, lang), text["left"]),
             (f'{ready}/{len(project["routes"])}', text["ready"]))
    for x, (value, name) in zip((PAD, 330, 620), stats):
        body += title(x, 530, value, 58, BONE) + label(x, 566, name, 24)
    return svg(600, alt, body)


def route_card(project, text):
    lang, row = text["lang"], 146
    body, alts = "", []
    for i, route in enumerate(project["routes"]):
        lines, translated, reviewed = count(route)
        t = percent(translated, lines)
        y, state = i * row, status(lines, translated, reviewed)
        name = local(route["name"], lang)
        if i:
            body += f'<path fill="{ASH}" d="M{PAD} {y}h{W - 2 * PAD}v2H{PAD}z"/>'
        body += title(PAD, y + 56, name.upper(), 40, BONE)
        body += label(PAD + width(name.upper(), 40) + 18, y + 54, text["status"][state], 22, MUTED if not state else BITE)
        body += title(W - PAD, y + 56, f"{t}%", 40, BITE if t else MUTED, end=True)
        body += fangs(PAD, y + 72, W - 2 * PAD, 26, translated, lines, BITE, f"t{i}")
        if reviewed is None:
            right = f'{text["source"]}: {sources(route, text)}' if sources(route, text) else ""
        else:
            right = f'{text["reviewed"]}: {percent(reviewed, lines)}%'
            body += (f'<path fill="{ASH}" d="M{PAD} {y + 102}h{W - 2 * PAD}v5H{PAD}z"/>'
                     f'<path fill="{BONE}" d="M{PAD} {y + 102}h{(W - 2 * PAD) * reviewed / (lines or 1):.1f}v5H{PAD}z"/>')
        left = text["row_left"].format(left=number(lines - translated, lang)) if translated < lines else text["row_done"]
        body += label(PAD, y + 133, text["row"].format(done=number(translated, lang), total=number(lines, lang)) + " · " + left, 21)
        body += label(W - PAD, y + 133, right, 21, BONE, end=True)
        alts.append(describe(name, lines, translated, reviewed, text))
    return svg(len(project["routes"]) * row + 12, ". ".join(alts), body), ". ".join(alts)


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

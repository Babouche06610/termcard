#!/usr/bin/env python3
"""Turns a text file into an animated terminal, as an SVG for your README.

    python termcard.py demo.txt            writes demo.svg
    python termcard.py demo.txt --run      runs the commands and shows their real output
    python termcard.py demo.txt --check    fails if demo.svg is out of date

The text file:

    title: my-tool             optional: title, theme, speed, width, loop
    $ my-tool --version        a line that starts with $ is typed
    1.4.2                      the rest appears at once
    # this is a comment        in gray
    + it worked                in green
    ! it failed                in red
"""
import argparse
import os
import pathlib
import re
import subprocess
import sys
import unicodedata
from html import escape

# background, bar, text, then: gray, red, green, yellow, blue, purple, cyan
THEMES = {
    "dark": ["#15161a", "#1f2127", "#e4e4e8", "#8b8e98", "#ff7a86", "#57d6a4", "#f0c36a", "#7eb0ff", "#b79bff", "#6fd3e0"],
    "light": ["#ffffff", "#ededf1", "#23242a", "#6a6d77", "#c0263a", "#0a7a50", "#8a5a00", "#1f5fd0", "#5b35d5", "#0b7285"],
}
NAMES = ["back", "bar", "text", "gray", "red", "green", "yellow", "blue", "purple", "cyan"]
ANSI = {30: "gray", 31: "red", 32: "green", 33: "yellow", 34: "blue", 35: "purple", 36: "cyan", 37: "text"}
ANSI.update({code + 60: name for code, name in list(ANSI.items())})
SIZE, CELL, LINE, PAD, BAR = 15, 9, 23, 20, 36
SETTINGS = {"title": "", "theme": "auto", "speed": "1", "width": "0", "loop": "no"}


def read(text):
    """(settings, lines)"""
    settings, lines = dict(SETTINGS), text.expandtabs(4).rstrip("\n").split("\n")
    while lines and (match := re.fullmatch(r"(\w+):\s*(.*)", lines[0])) and match[1] in settings:
        settings[match[1]] = match[2].strip()
        lines.pop(0)
    while lines and not lines[0].strip():
        lines.pop(0)
    if settings["theme"] not in [*THEMES, "auto"]:
        sys.exit(f"unknown theme: {settings['theme']}. Choose dark, light or auto")
    for name in ("speed", "width"):
        try:
            settings[name] = float(settings[name])
        except ValueError:
            sys.exit(f"{name} must be a number, not {settings[name]!r}")
    if settings["speed"] <= 0:
        sys.exit("speed must be above 0")
    settings["loop"] = settings["loop"].lower() in ("yes", "true", "1")
    return settings, lines


def run_commands(lines, folder):
    """Keeps the commands and the comments, and replaces the rest by what really happens."""
    out, shell = [], os.environ.get("SHELL") if os.name != "nt" else None
    for line in lines:
        if line.startswith("$ "):
            done = subprocess.run(line[2:], shell=True, cwd=folder, executable=shell, text=True, encoding="utf-8", errors="replace",
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60,
                                  env={**os.environ, "FORCE_COLOR": "1", "CLICOLOR_FORCE": "1", "PYTHONIOENCODING": "utf-8"})
            out += [line, *("\0" + x for x in done.stdout.expandtabs(4).rstrip("\n").split("\n") if done.stdout.strip())]
        elif line.startswith("#") or not line.strip():
            out.append(line)
    return out


def pieces(line):
    """Cuts a line where the color changes: [(color, bold, text)]"""
    if line.startswith("$ "):
        return [("purple", True, "$ "), ("text", False, line[2:])]
    if line.startswith("\0"):  # real output: only its own colors count
        line = line[1:]
    elif line[:1] in "#!+" and line[:1]:
        return [({"#": "gray", "!": "red", "+": "green"}[line[0]], False, line if line[0] == "#" else line[2:] if line[1:2] == " " else line[1:])]
    out, color, bold = [], "text", False
    for i, part in enumerate(re.split(r"\x1b\[([\d;]*)m", line)):
        if i % 2:
            for code in (int(c or 0) for c in part.split(";")):
                if code == 0:
                    color, bold = "text", False
                elif code == 1:
                    bold = True
                elif code == 2:
                    color = "gray"
                elif code == 39:
                    color = "text"
                elif code in ANSI:
                    color = ANSI[code]
        else:
            part = re.sub(r"\x1b\[[\d;?]*[A-Za-z]|[\x00-\x08\x0b-\x1f\x7f]", "", part)
            if part:
                out.append((color, bold, part))
    return out


def cells(text):
    """How many columns a text takes. Emoji and Chinese take two."""
    return sum(0 if unicodedata.combining(c) or c in "\u200d\ufe0f" else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def draw(settings, lines):
    rows = [pieces(line) for line in lines]
    typed = [line.startswith("$ ") for line in lines]
    columns = max([cells("".join(t for _, _, t in row)) + 1 for row in rows] + [int(settings["width"]), 40])
    width, height = columns * CELL + 2 * PAD, BAR + len(rows) * LINE + 2 * PAD - 8

    # When does each line start? Typing takes time, output comes in one block.
    clock, times = 0.4, []
    for i, line in enumerate(lines):
        if typed[i]:
            clock += 0.7 if i else 0
            length = max(1, cells(line[2:]))
            times.append((clock, clock + 0.2 + length * 0.045))
            clock = times[-1][1] + 0.35
        else:
            times.append((clock, clock))
            clock += 0.06
    total = clock + (3 if settings["loop"] else 0.1)
    percent = lambda t: f"{t / total * 100:.2f}%"
    repeat = "infinite" if settings["loop"] else "1"

    colors = THEMES["dark" if settings["theme"] == "auto" else settings["theme"]]
    css = ["svg{" + "".join(f"--{n}:{c};" for n, c in zip(NAMES, colors)) + "}"]
    if settings["theme"] == "auto":
        css.append("@media(prefers-color-scheme:light){svg{" + "".join(f"--{n}:{c};" for n, c in zip(NAMES, THEMES["light"])) + "}}")
    css.append(f"text{{font:{SIZE}px ui-monospace,SFMono-Regular,Consolas,Menlo,monospace;white-space:pre}}.b{{font-weight:700}}")
    css += [f".{n}{{fill:var(--{n})}}" for n in NAMES]
    css.append(f".l,.c{{animation:{total / settings['speed']:.2f}s linear {repeat} both}}")
    body = []
    for i, (row, (start, end)) in enumerate(zip(rows, times)):
        if not row:
            continue
        y, x, spans = i * LINE, 0, []
        for color, bold, text in row:
            size = cells(text) * CELL
            spans.append(f'<text class="{color}{" b" if bold else ""}" x="{x}" y="17" textLength="{size}" xml:space="preserve">{escape(text, quote=False)}</text>')
            x += size
        css.append(f"#l{i}{{animation-name:l{i}}}@keyframes l{i}{{0%,{percent(start)}{{opacity:0}}{percent(start + 0.01)},100%{{opacity:1}}}}")
        cover = ""
        if typed[i]:  # a box in the color of the background slides away, letter by letter
            letters = max(1, cells(lines[i][2:]))
            css.append(f"#c{i}{{animation-name:c{i}}}@keyframes c{i}{{0%,{percent(start + 0.2)}{{transform:none;animation-timing-function:steps({letters})}}"
                       f"{percent(end)},100%{{transform:translateX({letters * CELL}px)}}}}")
            css.append(f"#k{i}{{animation-name:k{i}}}@keyframes k{i}{{0%,{percent(end + 0.3)}{{opacity:1}}{percent(end + 0.31)},100%{{opacity:0}}}}")
            cover = (f'<g class="c" id="c{i}" transform="translate({width})"><path class="back" d="M{2 * CELL} 0h{width}v{LINE}h-{width}z"/>'
                     f'<path class="purple c" id="k{i}" d="M{2 * CELL} 3h{CELL}v18h-{CELL}z"/></g>')
        body.append(f'<svg class="l" id="l{i}" y="{y}" width="{width - PAD - 2}" height="{LINE}">{"".join(spans)}{cover}</svg>')
    css.append("@media(prefers-reduced-motion:reduce){.l,.c{animation:none!important}}")
    label = escape(settings["title"] or "terminal", quote=True)
    dots = "".join(f'<circle class="gray" cx="{PAD + 5 + i * 18}" cy="{BAR / 2:g}" r="5" opacity=".55"/>' for i in range(3))
    title = f'<text class="gray" x="{width / 2:g}" y="{BAR / 2 + 5:g}" text-anchor="middle">{label}</text>' if settings["title"] else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{label}">\n'
            f'<style>{"".join(css)}</style>\n<rect class="back" width="{width}" height="{height}" rx="9"/>\n'
            f'<path class="bar" d="M0 {BAR}V9a9 9 0 0 1 9-9H{width - 9}a9 9 0 0 1 9 9V{BAR}z"/>'
            f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="8.5" fill="none" stroke="#888" stroke-opacity=".3"/>{dots}{title}\n'
            f'<svg x="{PAD}" y="{BAR + PAD - 6}" width="{width - PAD}" height="{len(rows) * LINE}">\n' + "\n".join(body) + "\n</svg>\n</svg>\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("script", type=pathlib.Path, help="the text file")
    parser.add_argument("-o", "--output", type=pathlib.Path, help="the SVG to write (default: same name)")
    parser.add_argument("--run", action="store_true", help="run the commands. Only do this with files you trust")
    parser.add_argument("--check", action="store_true", help="fail if the SVG is out of date, without writing it")
    args = parser.parse_args()
    output = args.output or args.script.with_suffix(".svg")
    if output.resolve() == args.script.resolve():
        sys.exit("the script and the output are the same file")
    settings, lines = read(args.script.read_text(encoding="utf-8"))
    if not lines:
        sys.exit(f"{args.script} has no lines to show")
    if args.run:
        lines = run_commands(lines, args.script.resolve().parent)
    svg = draw(settings, lines)
    if args.check:
        if not output.exists() or output.read_text(encoding="utf-8") != svg:
            sys.exit(f"{output} is out of date")
        return
    output.write_bytes(svg.encode("utf-8"))
    print(f"{output} ({len(svg.encode()) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()

import base64
import datetime
import html
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ADDON_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = ADDON_DIR.parent
DOCS_DIR = ADDON_DIR / "docs"
sys.path.insert(0, str(REPO_DIR))

from plantL.presets import PRESETS


def encoded_image(name):
    source = DOCS_DIR / f"{name}.png"
    converter = shutil.which("magick")
    if converter:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / f"{name}.jpg"
            subprocess.run([converter, str(source), "-resize", "900x900>", "-quality", "84", str(target)], check=True)
            return "image/jpeg", base64.b64encode(target.read_bytes()).decode()
    return "image/png", base64.b64encode(source.read_bytes()).decode()


def figure(match):
    name, caption = match.group(1), match.group(2)
    mime, data = encoded_image(name)
    return (
        f'<figure><img src="data:{mime};base64,{data}" alt="{html.escape(caption)}">'
        f"<figcaption>{html.escape(caption)}</figcaption></figure>"
    )


def grammar_tables():
    sections = []
    for preset in PRESETS.values():
        grammar = preset.grammar
        rows = [f"<tr><td>ω</td><td><code>{html.escape(grammar.axiom)}</code></td><td>aksjomat</td></tr>"]
        for symbol, productions in grammar.rules.items():
            for weight, successor in productions:
                rows.append(
                    f"<tr><td><code>{symbol} →</code></td><td><code>{html.escape(successor)}</code></td>"
                    f"<td>{weight:.2f}</td></tr>"
                )
        for symbol, successor in grammar.terminal.items():
            rows.append(
                f"<tr><td><code>{symbol} ⇒</code></td><td><code>{html.escape(successor)}</code></td>"
                f"<td>terminalna</td></tr>"
            )
        parameters = (
            f"iteracje {preset.iterations} · kąt {preset.angle:g}° · dywergencja {preset.roll_angle:g}° · "
            f"segment {preset.segment_length * 100:g} cm · tropizm {preset.tropism:+g}"
        )
        sections.append(
            f"<h3>{html.escape(preset.label)}</h3><p>{html.escape(preset.description)}. "
            f"<span style=\"color:var(--muted)\">{parameters}</span></p>"
            f"<table><tr><th style=\"width:70px\">Symbol</th><th>Następnik</th><th style=\"width:110px\">Waga</th></tr>"
            f"{''.join(rows)}</table>"
        )
    return "\n".join(sections)


def unit_test_count():
    suite = unittest.defaultTestLoader.discover(str(ADDON_DIR / "tests"), top_level_dir=str(REPO_DIR))
    return suite.countTestCases()


def smoke_check_count():
    source = (ADDON_DIR / "tests" / "blender_smoke.py").read_text()
    return len(re.findall(r"^\s*check\(", source, flags=re.MULTILINE))


def blender_version():
    blender = shutil.which("blender")
    if not blender:
        return "5.2"
    output = subprocess.run([blender, "--version"], capture_output=True, text=True).stdout
    match = re.search(r"Blender (\d+\.\d+\.\d+)", output)
    return match.group(1) if match else "5.2"


def main():
    template = (DOCS_DIR / "raport_template.html").read_text()
    content = re.sub(r"\{\{img:([a-z_0-9]+)\|([^}]*)\}\}", figure, template)
    replacements = {
        "{{grammars}}": grammar_tables(),
        "{{unit_count}}": str(unit_test_count()),
        "{{smoke_count}}": str(smoke_check_count()),
        "{{blender_version}}": blender_version(),
        "{{date}}": datetime.date.today().strftime("%d.%m.%Y"),
    }
    for key, value in replacements.items():
        content = content.replace(key, value)
    leftover = re.findall(r"\{\{[^}]+\}\}", content)
    if leftover:
        raise SystemExit(f"Unfilled placeholders: {leftover}")
    output = ADDON_DIR / "RAPORT.html"
    output.write_text(content)
    print(f"Wrote {output} ({output.stat().st_size // 1024} KiB)")


main()

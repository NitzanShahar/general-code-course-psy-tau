"""Build the sample exam PDF from site/exam_sample.html (linked from the admin page, on both sites).

The command list at the end comes from site/content/commands.json, so it always matches the "רשימת פקודות" page.
Printed with headless Edge/Chrome, like the syllabus.

Usage: python tools/build_exam_sample.py   ->  files/exam/exam_sample.pdf
       python tools/build_exam_sample.py other.pdf   (when exam_sample.pdf is open in a viewer and locked)
"""
import html
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from build_syllabus import BROWSERS, PORT, ROOT, SITE

# the code of the two reading questions (part B); line numbers are added when the page is built
CODE_PY = """scores = [55, 80, 62, 90]

def add_bonus(score, bonus):
    return score + bonus

passed = []
for s in scores:
    new = add_bonus(s, 5)
    if new > 60:
        passed.append(new)

print(passed)
print(len(passed))"""

CODE_R = """library(dplyr)

df = read.csv("sleep.csv")

df = df |>
  filter(!is.na(hours), age > 18)

df$short_sleep = df$hours < 7

df |>
  group_by(short_sleep) |>
  summarise(mean_score = mean(score))"""


# terminal commands taught in week 1; only in the exam, not in commands.json (the "רשימת פקודות" page and AGENTS.md)
TERMINAL = [{"pkg": "terminal", "cmds": ["pwd", "ls", "cd folder", "cd ..", "mkdir folder", "touch file.py", "which python",
                                         "echo $PATH", "python file.py", "Rscript file.R"]}]


def numbered_code(code):
    rows = [f"<i>{n}</i>{html.escape(line)}" for n, line in enumerate(code.split("\n"), 1)]
    return '<div class="code">' + "\n".join(rows) + "</div>"


def command_list(groups):
    out = []
    for g in groups:
        load = f'<span class="load">{html.escape(g["load"])}</span>' if g.get("load") else ""
        items = "".join(f"<span>{html.escape(c)}</span>" for c in g["cmds"])
        name = g["pkg"].replace("Python (מובנה)", "built-in")
        out.append(f'<div class="grp"><b>{html.escape(name)}</b><div>{load}{items}</div></div>')
    return "".join(out)


def main():
    lists = json.loads((SITE / "content" / "commands.json").read_text(encoding="utf-8"))["lists"]
    page = (SITE / "exam_sample.html").read_text(encoding="utf-8")
    page = (page.replace("{logo}", "img/tau-logo.png")
                .replace("{code_py}", numbered_code(CODE_PY))
                .replace("{code_r}", numbered_code(CODE_R))
                .replace("{cmds_sh}", command_list(TERMINAL))
                .replace("{cmds_r}", command_list(lists["r"]))
                .replace("{cmds_py}", command_list(lists["py"])))
    page = re.sub(r"\{lines:(\d+)\}", lambda m: '<div class="line"></div>' * int(m[1]), page)
    page = re.sub(r"\{numbered:(\d+)\}", lambda m: '<div class="lines">' + "".join(
        f'<div class="cl">{n}</div>' for n in range(1, int(m[1]) + 1)) + "</div>", page)
    tmp = SITE / "_exam_sample_print.html"
    tmp.write_text(page, encoding="utf-8")
    out = ROOT / "files" / "exam" / (sys.argv[1] if len(sys.argv) > 1 else "exam_sample.pdf")
    browser = next(b for b in BROWSERS if Path(b).exists())
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=SITE,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.5)
        with tempfile.TemporaryDirectory() as profile:
            pdf = Path(profile) / "out.pdf"
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                            "--virtual-time-budget=8000", f"--print-to-pdf={pdf}", f"http://127.0.0.1:{PORT}/{tmp.name}"],
                           capture_output=True, timeout=120)
            out.write_bytes(pdf.read_bytes())
    finally:
        server.terminate()
        tmp.unlink()
    print(out, f"{out.stat().st_size / 1e3:.0f} KB")


if __name__ == "__main__":
    main()

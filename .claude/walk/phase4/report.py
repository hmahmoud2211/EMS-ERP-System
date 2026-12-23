"""§3's table of pictures in the Phase 4 gate report, and the pictures as small JPEGs.

Run once the four passes are done: python3 .claude/walk/phase4/report.py
It replaces the word PICTURES in the report with the table (macOS `sips` makes the JPEGs).
A later gate copies this file and changes STEPS, the report, and the folder."""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import REPO, WORK  # noqa: E402

SHOTS = WORK / "shots"
OUT = REPO / "docs" / "gates" / "phase-4"
REPORT = REPO / "docs" / "gates" / "PHASE_4_GATE.md"
STEPS = [
    ("home-figures", "The engineer's Home: the pipeline and quotations"),
    ("qualify", "Qualifying a lead"),
    ("line", "A line of the bill of quantities"),
    ("quotation-figures", "The quotation: cost and margin, for the engineer"),
    ("decide-quotation", "The sales manager decides"),
    ("record-accepted", "The customer's answer"),
    ("won", "The opportunity, moved to won"),
    ("make-contract", "Making the contract"),
    ("contract-milestones", "Its milestones and margin"),
    ("decide-contract", "The general manager decides"),
    ("signed", "Signed: active"),
    ("engineer-sees-contract", "Not the engineer's: not found"),
    ("import-problems", "Importing customers: the file's problems"),
    ("imported", "Imported"),
]
MODES = [("en-light", "English, light"), ("en-dark", "English, dark"),
         ("ar-light", "Arabic, light"), ("ar-dark", "Arabic, dark")]
# Pictures taken again after a correction, by pass prefix and the retake's own number.
RETAKEN = {"home-figures": "01", "engineer-sees-contract": "02"}


def source(mode, shot):
    if mode.startswith("en") and shot in RETAKEN:
        return SHOTS / f"{mode}-{RETAKEN[shot]}-{shot}.png"
    found = sorted(SHOTS.glob(f"{mode}-[0-9][0-9]-{shot}.png"))
    assert len(found) == 1, (mode, shot, found)
    return found[0]


OUT.mkdir(exist_ok=True)
rows = ["| Step | " + " | ".join(name for _, name in MODES) + " |", "|---|---|---|---|---|"]
for k, (shot, title) in enumerate(STEPS, 1):
    cells = []
    for mode, name in MODES:
        new = f"{mode}-{k:02d}-{shot}.jpg"
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "70",
                        "--resampleWidth", "330", str(source(mode, shot)), "--out", str(OUT / new)],
                       check=True, capture_output=True)
        cells.append(f'<img src="phase-4/{new}" width="160" alt="{title}, {name}">')
    rows.append(f"| {title} | " + " | ".join(cells) + " |")
text = REPORT.read_text()
assert "PICTURES" in text, "the report has no PICTURES to replace"
REPORT.write_text(text.replace("PICTURES", "\n".join(rows)))
print(len(STEPS) * len(MODES), "pictures")

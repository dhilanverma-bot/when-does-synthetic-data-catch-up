"""Writes gen/p4_genecon.tex from the Phase 3 collection records (programs b and c)."""
import json, os
from pathlib import Path

HERE = Path(__file__).resolve().parent
C = HERE.parent.parent / "phase3" / "controllers"
rows = []
for d in ["can_b", "can_c", "square_b", "square_c"]:
    col, hist = json.loads((C / d / "collection.json").read_text()), json.loads((C / d / "history.json").read_text())
    hours = col["frames"] / 20 / 3600
    mb = os.path.getsize(C / d / "demos.npz") / 1e6
    name = d.replace("_", " ").title().replace("Square", "Square").replace(" B", " b").replace(" C", " c")
    rows.append(f"{name} & {len(hist)} & {sum(h['model_call']['seconds'] for h in hist):.0f} & {col['successes']}/{col['attempts']} & "
                f"{hours:.2f} & {col['seconds'] / hours:.0f} & {mb / hours:.0f} \\\\")
(HERE / "gen" / "p4_genecon.tex").write_text(
    "\\begin{tabular}{lrrrrrr}\\toprule\nProgram & Versions & Model s & Accepted & Sim h & Core-s per sim h & MB per sim h \\\\ \\midrule\n"
    + "\n".join(rows) + "\n\\bottomrule\\end{tabular}\n")

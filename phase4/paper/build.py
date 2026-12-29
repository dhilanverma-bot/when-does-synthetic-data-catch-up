"""Builds the Phase 4 drafts. Run ../analyze4.py and ../assets4.py first."""
import subprocess
from pathlib import Path
import bib

HERE = Path(__file__).resolve().parent
subprocess.run(["python3", str(HERE / "gen_econ.py")], check=True)
for doc in ["workshop", "anonymous", "report", "supplement", "anon_supplement", "poster"]:
    if doc in ("workshop", "anonymous", "report"):
        bib.write("workshop" if doc == "anonymous" else doc, HERE)
    r = subprocess.run(["tectonic", "--keep-logs", f"{doc}.tex"], cwd=HERE, capture_output=True, text=True)
    print(doc, "ok" if r.returncode == 0 else "FAILED\n" + r.stderr[-2000:])
    for line in (HERE / f"{doc}.log").read_text(errors="replace").splitlines():
        if "Output written" in line or "undefined" in line.lower() and "Warning" in line or line.startswith("Overfull \\hbox"):
            print("   ", line[:160])

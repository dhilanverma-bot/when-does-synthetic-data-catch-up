"""Ask a language model to author 12x12 maps. Run once; the saved file is what experiments use."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

PROMPT = """Design 10 different 12x12 navigation maps for training a robot to get around a virtual city or building.
Each map is a list of exactly 12 strings of exactly 12 characters, '.' for open and '#' for wall.
Vary the structure widely (streets, city blocks, rooms with doors, warehouse aisles, plazas, mazes, clutter).
Keep roughly 15% to 30% walls and keep open areas connected. Reply with only a JSON array of the 10 maps."""
OUT = Path(__file__).with_name("llm_maps.json")

if __name__ == "__main__":
    maps, models = [], set()
    themes = ["outdoor streets", "indoor rooms and corridors", "warehouses, factories and homes", "irregular clutter"]
    for theme in themes * 3:
        if len(maps) >= 60:
            break
        try:
            res = json.loads(subprocess.run(
            ["claude", "-p", "--model", "sonnet", "--system-prompt", "You write test data.", "--tools", "",
             "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
             "--output-format", "json", "--effort", "low"], input=f"{PROMPT}\nEmphasis this time: {theme}.",
                capture_output=True, text=True, timeout=300, cwd=tempfile.mkdtemp()).stdout)
        except subprocess.TimeoutExpired:
            print(theme, "timed out", flush=True)
            continue
        models |= set(res.get("modelUsage", {}))
        # Take every well-formed block of 12 rows, so one typo does not lose the whole reply.
        for block in re.findall(r'\[\s*(?:"[.#]{12}"\s*,?\s*){12}\]', res["result"]):
            m = re.findall(r'"([.#]{12})"', block)
            ok = len(m) == 12 and all(len(r) == 12 and set(r) <= {".", "#"} for r in m)
            if ok and m not in maps and sum(r.count("#") for r in m) <= 72:
                maps.append(m)
        print(theme, len(maps), flush=True)
        OUT.with_suffix(".partial").write_text(json.dumps(maps))
    OUT.write_text(json.dumps({"models": sorted(models), "prompt": PROMPT, "maps": maps[:60]}, indent=1))
    density = [sum(r.count("#") for r in m) / 144 for m in maps[:60]]
    print(len(density), "maps, mean wall density", round(sum(density) / len(density), 3), sorted(models))

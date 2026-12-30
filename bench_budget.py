from pathlib import Path
import argparse
import json
import shutil
from step_mesh import generate
from export_mesh import export

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    band = parser.add_mutually_exclusive_group()
    band.add_argument("--wide", action="store_true", help="Generate the wider refinement band for comparison")
    band.add_argument("--narrow", action="store_true")
    args = parser.parse_args()
    fixture = Path("examples/feature_fixture.step")
    case = json.loads(Path("examples/root_budget.json").read_text())
    stage = Path.home()/".comsol/v62/applications/files/user/ai-mesh-061"
    stage.mkdir(exist_ok=True, parents=True)
    prefix = "trim"
    if args.narrow:
        case["strategy"] = "root_narrow"
        prefix = "lean"
    if args.wide:
        case["strategy"] = "root_wide"
        prefix = "budget"
    for key, scale in [(prefix, 1.), (prefix+"Fine", .85)]:
        work = Path("exports/bench")/key
        generate(fixture, work, case=case, scale=scale)
        meta = export(work/"mesh.msh", work)
        shutil.copy(work/"mesh.mphtxt", stage/(key+".mphtxt"))
        print(key, meta["tet4"], flush=True)

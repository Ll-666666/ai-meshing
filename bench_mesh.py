from pathlib import Path
from step_mesh import generate
from export_mesh import export
import json, shutil

root=Path("exports/bench")
stage=Path.home()/".comsol/v62/applications/files/user/ai-mesh-061"
stage.mkdir(parents=True,exist_ok=True)
fixture=Path("examples/feature_fixture.step")
shutil.copy(fixture,stage)
for scale in [1.,1.5,.8]:
    for family,base in [("geo","feature_fixture"),("plan","stress")]:
        key=family+("" if scale==1 else str(round(scale*100)))
        work=root/key
        src=Path("step_results")/base if scale==1 else work
        if scale!=1:
            case=json.loads(Path("examples/solid_case.json").read_text()) if family=="plan" else None
            generate(fixture,src,case=case,scale=scale)
        meta=export(src/"mesh.msh",work)
        shutil.copy(work/"mesh.mphtxt",stage/(key+".mphtxt"))
        print(key,meta["tet4"],flush=True)

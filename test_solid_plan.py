import json
from pathlib import Path
import pytest
import gmsh
from step_mesh import generate

def test_static(tmp_path):
    fixture = Path("examples/feature_fixture.step")
    case = json.loads(Path("examples/solid_case.json").read_text(encoding="utf-8-sig"))
    def run():
        return generate(fixture,tmp_path,case=case,plan_only=True)["rules"]
    def rules(rows,role):
        return [r for r in rows if r["role"]==role]
    a = run()
    assert len(rules(a,"support"))==2
    assert len(rules(a,"load")[0]["ids"])==2
    focus, = rules(a,"focus")
    assert focus["dim"]==1 and len(focus["ids"])==2
    assert focus["mm"]==pytest.approx(.4)
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal",0)
        gmsh.model.occ.importShapes(str(fixture.resolve()))
        gmsh.model.occ.synchronize()
        mids = [gmsh.model.occ.getCenterOfMass(1,e) for e in focus["ids"]]
        assert sorted(round(p[1],5) for p in mids)==[38,40]
        assert all(abs(p[2]-12)<1e-6 for p in mids)
    finally:
        gmsh.finalize()
    case["objective"]="displacement"
    b=run()
    for role in ["load","focus","support"]:
        assert rules(b,role)[0]["mm"]>rules(a,role)[0]["mm"]
    case["loads"]=[dict(region="blind_hole",type="pressure")]
    case["constraints"]=[dict(region="bottom",type="roller")]
    case["focus"]=["fillet"]
    c=run()
    assert rules(c,"load")[0]["ids"]==next(r["ids"] for r in c if r["region"]=="blind_hole")
    assert rules(c,"support")[0]["ids"]!=rules(a,"support")[0]["ids"]
    assert rules(c,"focus")[0]["dim"]==2
    case["focus"]=["face:9999"]
    with pytest.raises(ValueError,match="No geometry"):
        run()
    assert not (tmp_path/"mesh.vtu").exists()

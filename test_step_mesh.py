import gmsh
import numpy as np
import pytest
from step_mesh import generate


def test_stp_solid_and_assembly(tmp_path):
    box = tmp_path/"offset.STP"
    both = tmp_path/"assembly.step"
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal",0)
        gmsh.model.add("offset")
        occ = gmsh.model.occ
        occ.addBox(8,2,-3,20,6,3)
        occ.synchronize()
        original = tmp_path/"box.step"
        gmsh.write(str(original))
        original.rename(box)
        occ.addBox(45,0,0,2,2,2)
        occ.synchronize()
        gmsh.write(str(both))
    finally:
        gmsh.finalize()
    r = generate(box,tmp_path/"results")
    assert not r["cylinders"] and len(r["faces"])==6
    assert np.isclose(r["mesh_mm3"],360)
    with pytest.raises(ValueError,match="one solid"):
        generate(both,tmp_path/"invalid")


def test_plate(tmp_path):
    from pathlib import Path
    path = Path("plate/plate.step")
    if not path.exists():
        pytest.skip("Run plate_mesh.py first")
    r = generate(path,tmp_path)
    assert np.allclose(r["dimensions_mm"],[100,50,5])
    assert np.isclose(r["cad_mm3"],(5000-25*np.pi)*5)
    assert "hole" in r["faces"]
    assert r["cylinders"][0]["arc_segments"]==[64,64]
    assert r["volume_error_pct"]<.01
    assert r["min_SICN"]>0

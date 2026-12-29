"""Check geometry-only detection independently of face numbering and meshing."""
from pathlib import Path
import gmsh
import numpy as np
import pytest
from features import detect
from make_fixture import build

@pytest.mark.parametrize("rotated",[False,True])
def test_fixture(tmp_path,rotated):
    path = tmp_path/"part.step"
    build(path,rotated)
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal",0)
        m = gmsh.model
        m.occ.importShapes(str(path))
        m.occ.synchronize()
        solid, = m.getEntities(3)
        found = detect(solid[1])
        expected = [
            ("through_hole",[20,18,6],dict(diameter_mm=10,depth_mm=12)),
            ("through_hole",[80,18,6],dict(diameter_mm=8,depth_mm=12)),
            ("blind_hole",[50,18,8.5],dict(diameter_mm=12,depth_mm=7)),
            ("fillet",[6-3*np.sqrt(2),6-3*np.sqrt(2),6],dict(radius_mm=6)),
            ("chamfer",[98.5,1.5,6],dict(leg1_mm=3,leg2_mm=3,angle_deg=45)),
            ("thin_wall",[50,39,21],dict(width_mm=2)),
            ("narrow_gap",[50,40.75,21],dict(width_mm=1.5))]
        assert len(found)==len(expected),found
        for kind,p,dims in expected:
            if rotated:
                from scipy.spatial.transform import Rotation
                p = Rotation.from_rotvec(np.array([1,2,3])*.61/np.sqrt(14)).apply(p)+[-17,4,9]
            match, = [f for f in found if f["kind"]==kind and
                      np.allclose(p,f["position_mm"],atol=1e-5)]
            for key,val in dims.items():
                assert match[key]==pytest.approx(val)
        assert len(detect(solid[1],wall=1,gap=1,bevel=2))==4
    finally:
        gmsh.finalize()

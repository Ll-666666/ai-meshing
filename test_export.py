import meshio
import numpy as np
import pytest
from export_mesh import export, SIDES
from verify_export import verify

def test_export(tmp_path):
    src=tmp_path/"sample.msh"
    xyz=np.array([[0.,0,0],[1.,0,0],[0,2.,0],[0,0,3.]])
    def write(tet, n=4):
        meshio.write(src,meshio.Mesh(xyz,[("triangle",np.array(SIDES[:n])),("tetra",[tet])],
            cell_data={k:[np.arange(2,2+n),np.array([1])] for k in ("gmsh:physical","gmsh:geometrical")},
            field_data={"solid":[1,3],**{"face_"+str(i):[i+2,2] for i in range(n)}}),
            file_format="gmsh22")
    write([0,1,2,3])
    out=tmp_path/"export"
    report=export(src,out)
    assert len(report["groups"])==4
    assert report["groups"][0]["area"]==1
    verify(src,out)
    write([0,1,2,3],3)
    with pytest.raises(ValueError,match="incomplete"):
        export(src,out)
    write([0,2,1,3])
    with pytest.raises(ValueError,match="nonpositive"):
        export(src,out)

"""Read back exchange files independently and check every set."""
import json
from pathlib import Path
import sys
import meshio
import numpy as np
from export_mesh import SIDES

def verify(source,out):
    raw=meshio.read(source)
    tet=raw.cells_dict["tetra"]
    meta=json.loads((out/"groups.json").read_text())
    tri=raw.cells_dict["triangle"]
    ids=raw.cell_data_dict["gmsh:physical"]["triangle"]
    sets={}
    surfaces={}
    for row in meta["groups"]:
        face=tri[ids==row["physical"]]
        sets[row["index"]]=set(np.unique(face)+1)
        surfaces[row["name"]]=set(map(tuple,np.sort(face,axis=1)))
    for ext in ("inp","bdf"):
        reread=meshio.read(out/("mesh."+ext))
        np.testing.assert_allclose(raw.points,reread.points,atol=1e-10)
        np.testing.assert_array_equal(tet,reread.cells_dict["tetra"])
        print(ext,len(reread.points),len(tet))
        if ext=="inp":
            for row in meta["groups"]:
                assert set(reread.point_sets[row["name"]]+1)==sets[row["index"]]
    found={}
    for line in (out/"mesh.bdf").read_text().splitlines():
        values=line.split(",")
        if values[0]=="SET1":
            tag=int(values[1])
            found[tag]=set(map(int,values[2:]))
        if values[0]=="+":
            found[tag].update(map(int,values[1:]))
    assert found==sets
    faces={}
    name=None
    for line in (out/"mesh.inp").read_text().splitlines():
        if line.startswith("*"):
            name=None
            if line.startswith("*SURFACE"):
                name=line.split("=")[-1]
                faces[name]=set()
        elif name:
            eid,side=line.split(", S")
            faces[name].add(tuple(sorted(tet[int(eid)-1,SIDES[int(side)-1]])))
    assert faces==surfaces
    print("Validated INP surfaces, node sets and BDF node sets",len(sets))

if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))

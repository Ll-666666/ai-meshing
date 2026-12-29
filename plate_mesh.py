from pathlib import Path
import json
import gmsh as g
import numpy as np
import meshio
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

out = Path(__file__).resolve().parent / "plate"
out.mkdir(exist_ok=True)
L,W,T,R = 100.,50.,5.,5.  # mm
m = g.model
mesh = m.mesh

def run(name, refine, ax):
    g.clear()
    m.add(name)
    occ = m.occ
    box = occ.addBox(-L/2,-W/2,0,L,W,T)
    tool = occ.addCylinder(0,0,-1,0,0,T+2,R)
    occ.cut([(3,box)],[(3,tool)])
    occ.synchronize()
    if refine:
        g.write(str(out/"plate.step"))
    faces = {}
    for d,s in m.getEntities(2):
        x,y,z = occ.getCenterOfMass(d,s)
        label = ("hole" if m.getType(d,s)=="Cylinder" else
                 "left" if np.isclose(x,-L/2) else "right" if np.isclose(x,L/2) else
                 "front" if np.isclose(y,-W/2) else "back" if np.isclose(y,W/2) else
                 "top" if np.isclose(z,T) else "bottom")
        faces[label]=s
        m.addPhysicalGroup(2,[s],name=label)
    assert len(faces)==7
    m.addPhysicalGroup(3,[m.getEntities(3)[0][1]],name="solid")
    h = min(L/30,T/3)
    for key,val in dict(MeshSizeExtendFromBoundary=0,MeshSizeFromPoints=0,
                        MeshSizeFromCurvature=0,MeshSizeMax=h).items():
        g.option.setNumber("Mesh."+key,val)
    if refine:
        radius = (m.getBoundingBox(2,faces["hole"])[3]-m.getBoundingBox(2,faces["hole"])[0])/2
        f = mesh.field
        dist = f.add("Distance")
        f.setNumbers(dist,"SurfacesList",[faces["hole"]])
        f.setNumber(dist,"Sampling",100)
        field = f.add("Threshold")
        for key,val in dict(InField=dist,SizeMin=min(h,2*np.pi*radius/64),
                            SizeMax=h,DistMin=1,DistMax=9).items():
            f.setNumber(field,key,val)
        f.setAsBackgroundMesh(field)
    mesh.generate(3)
    ids,coords,_ = mesh.getNodes()
    xyz = np.empty((int(ids.max())+1,3))
    xyz[ids] = coords.reshape(-1,3)
    tags,conn = mesh.getElementsByType(4)
    tet = conn.reshape(-1,4)
    q = mesh.getElementQualities(tags,"minSICN")
    volumes = mesh.getElementQualities(tags,"volume")
    assert q.min()>0 and volumes.min()>0
    path = out/(name+".msh")
    g.option.setNumber("Mesh.MshFileVersion",2.2)
    g.option.setNumber("Mesh.Binary",1)
    g.write(str(path))
    data = meshio.read(path)
    assert len(data.cells_dict["tetra"])==len(tags)
    assert set(faces).issubset(data.field_data)
    meshio.write(out/(name+".vtu"),data)
    assert len(meshio.read(out/(name+".vtu")).cells_dict["tetra"])==len(tags)
    tri = mesh.getElementsByType(2,faces["top"])[1].reshape(-1,3)
    p = xyz[tri,:2]
    rim = np.isclose(np.linalg.norm(p,axis=2),R).sum(axis=1)==2
    n = int(rim.sum())
    ax.add_collection(PolyCollection(p,facecolors=np.where(rim,"#ffb951","#e0f2f2"),
                                     edgecolors="#165363",linewidths=.42))
    ax.set(xlim=(-14,14),ylim=(-14,14),aspect="equal",xlabel="x (mm)")
    ax.set_title(f"{name.title()}   /   {n} rim edges",loc="left",fontweight="bold")
    return dict(nodes=len(ids),tet4=len(tet),rim_edges=n,mean_rim_mm=float(2*R*np.sin(np.pi/n)),
                min_SICN=float(q.min()),mean_SICN=float(q.mean()),volume_mm3=float(volumes.sum()),
                volume_error_pct=float(abs(volumes.sum()/((L*W-np.pi*R**2)*T)-1)*100))

if __name__=="__main__":
    fig,axes = plt.subplots(1,2,figsize=(11,5.6),layout="constrained")
    g.initialize()
    try:
        g.option.setNumber("General.Terminal",0)
        results = {k:run(k,i,axes[i]) for i,k in enumerate(["uniform","refined"])}
        assert results["refined"]["rim_edges"]>results["uniform"]["rim_edges"]
    finally:
        g.finalize()
    fig.savefig(out/"comparison.png",dpi=145)
    report=json.dumps(results,indent=2)
    (out/"quality.json").write_text(report)
    print(report)

"""Fixed-coordinate benchmark for the supplied two-rib fixture."""
import json
from pathlib import Path
import numpy as np
import pyvista as pv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

def measure(folder, ax, label):
    r=json.loads((folder/"report.json").read_text(encoding="utf8"))
    data=pv.read(folder/"mesh.vtu")
    grid=data.extract_cells(data.celltypes==pv.CellType.TETRA)
    assert r["tet4"]==grid.n_cells and r["source"]=="feature_fixture.step"
    x,y,z=grid.cell_centers().points.T
    root=(x>=20)&(x<=80)&(abs(z-12)<=1)&(y>=37)&(y<=41)
    strip=(x>=20)&(x<=80)&(z>=13)&(z<=29)&(y>=38)&(y<=40)
    res={k:r[k] for k in ("nodes","tet4","min_SICN","mean_SICN","volume_error_pct")}
    for name,mask in [("root",root),("wall",strip)]:
        # Median length over the six edges of every selected tetrahedron.
        xyz=grid.points[grid.cells_dict[pv.CellType.TETRA][mask]]
        a,b=np.triu_indices(4,1)
        res[name+"_median_mm"]=float(np.median(np.linalg.norm(xyz[:,a]-xyz[:,b],axis=2)))
        res[name+"_tet4"]=len(xyz)
    cut=grid.slice(normal=(1,0,0),origin=(50,0,0))
    polys=[]
    faces=cut.faces
    i=0
    while i<len(faces):
        n=faces[i]
        polys.append(cut.points[faces[i+1:i+1+n],1:])
        i+=n+1
    ax.add_collection(PolyCollection(polys,facecolors="#d7efea",edgecolors="#164952",linewidths=.52))
    ax.add_patch(plt.Rectangle((37,11),4,2,edgecolor="#d84917",fill=False,linewidth=2))
    ax.set(xlim=(34,45),ylim=(8,19),aspect="equal",xlabel="Y (mm)")
    ax.set_title(f"{label}    /    {grid.n_cells:,} Tet4\nRoot median edge  {res['root_median_mm']:.3f} mm",loc="left")
    return res

if __name__=="__main__":
    fig,axes=plt.subplots(1,2,figsize=(11,6),layout="constrained")
    axes[0].set_ylabel("Z (mm)")
    out=Path("step_results/stress")
    a=measure(out.parent/"feature_fixture",axes[0],"Geometry")
    b=measure(out,axes[1],"Local stress")
    fig.suptitle("Thin rib   /   X = 50 mm     |     Orange: root sampling region",fontweight="bold")
    fig.savefig(out/"comparison.png",dpi=145)
    results=json.dumps(dict(baseline=a,planned=b),indent=2)
    print(results)
    (out/"comparison.json").write_text(results,encoding="utf8")

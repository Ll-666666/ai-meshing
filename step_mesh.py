"""Import one closed STEP solid and generate a named, graded Tet4 mesh."""
import argparse
import json
from pathlib import Path
import gmsh
import meshio
import numpy as np
from features import detect

model = gmsh.model
mesh = model.mesh


def inspect_faces(bounds, size):
    groups = {}
    cylinders = []
    eps = max(1e-6, np.ptp(bounds, axis=0).max()*1e-7)
    for d, tag in model.getEntities(2):
        kind = model.getType(d, tag)
        label = f"face_{tag}"
        if kind == "Plane":
            box = np.array(model.getBoundingBox(d, tag)).reshape(2, 3)
            for axis, labels in enumerate([("left","right"),("front","back"),("bottom","top")]):
                for side in (0,1):
                    if np.max(abs(box[:, axis]-bounds[side, axis])) < eps:
                        label = labels[side]
        if kind == "Cylinder":
            uv = np.mean(model.getParametrizationBounds(d, tag), axis=0)
            curvature = abs(model.getCurvature(d, tag, uv)[0])
            if np.isfinite(curvature) and curvature > 0:
                radius = float(1/curvature)
                # Opposite surface normals on a cylinder point apart on an
                # exterior wall, towards one another on an internal wall.
                uv2 = uv.copy()
                uv2[0] += .01
                delta = model.getValue(d, tag, uv2)-model.getValue(d, tag, uv)
                dn = model.getNormal(tag, uv2)-model.getNormal(tag, uv)
                label = "hole" if np.dot(delta,dn)<0 else "cylinder"
                cylinders.append(dict(face=tag, radius_mm=radius,
                    target_mm=min(size,2*np.pi*radius/64)))
        if label in groups:
            label += f"_{tag}"
        groups[label] = tag
        model.addPhysicalGroup(2,[tag],name=label)
    return groups, cylinders


def configure(size, cylinders, strategy=None):
    for key,value in dict(MeshSizeExtendFromBoundary=0,MeshSizeFromPoints=0,
                          MeshSizeFromCurvature=12,MeshSizeMax=size).items():
        gmsh.option.setNumber("Mesh."+key,value)
    from solid_plan import install
    fields = install([dict(r,global_mm=size) for r in strategy["rules"] if r["mm"]<size]) if strategy else []
    f = mesh.field
    for c in ([] if strategy else cylinders):
        if c["target_mm"] >= size:
            continue
        dist = f.add("Distance")
        f.setNumbers(dist,"SurfacesList",[c["face"]])
        f.setNumber(dist,"Sampling",100)
        t = f.add("Threshold")
        r = c["radius_mm"]
        for k,v in dict(InField=dist, SizeMin=c["target_mm"], SizeMax=size,
                        DistMin=.2*r, DistMax=1.8*r).items():
            f.setNumber(t,k,v)
        fields.append(t)
    if fields:
        combined = f.add("Min")
        f.setNumbers(combined,"FieldsList",fields)
        f.setAsBackgroundMesh(combined)


def generate(source, out, size=None, wall=3., gap=2., bevel=5., case=None, plan_only=False, scale=1.):
    source, out = Path(source).resolve(), Path(out).resolve()
    if not source.is_file() or source.suffix.lower() not in (".stp",".step"):
        raise ValueError("Select an existing STEP or STP file")
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal",0)
        gmsh.option.setString("Geometry.OCCTargetUnit","MM")
        model.add("import")
        model.occ.importShapes(str(source),highestDimOnly=False,format="step")
        model.occ.synchronize()
        solids = model.getEntities(3)
        if len(solids)!=1:
            raise ValueError(f"Expected one solid, found {len(solids)}")
        solid = solids[0]
        if set(model.getEntities(2)) != set(model.getBoundary([solid],oriented=False)):
            raise ValueError("Detached faces are not supported")
        cad = model.occ.getMass(*solid)
        bounds = np.array(model.getBoundingBox(*solid)).reshape(2,3)
        spans = bounds[1]-bounds[0]
        if cad<=0 or min(spans)<=0:
            raise ValueError("Invalid solid dimensions or volume")
        if size is None:
            size = float(min(max(spans)/30,min(spans)/3))
        if not np.isfinite(size) or size<=0:
            raise ValueError("Global size must be positive and finite")
        if cad/size**3>500000:
            raise ValueError("Estimated mesh too large. Review dimensions and specify --size in mm")
        model.addPhysicalGroup(3,[solid[1]],name="solid")
        groups, cylinders = inspect_faces(bounds,size)
        features = detect(solid[1],wall,gap,bevel)
        strategy = None
        if case is not None:
            from solid_plan import plan, explain
            strategy = plan(case,groups,features,cylinders,size)
            out.mkdir(parents=True,exist_ok=True)
            (out/"plan.md").write_text(explain(strategy),encoding="utf8")
            (out/"plan.json").write_text(json.dumps(strategy,ensure_ascii=False,indent=2),encoding="utf8")
            if plan_only:
                return strategy
        elif plan_only:
            raise ValueError("--plan-only needs --case")
        configure(size,cylinders,strategy)
        if not np.isfinite(scale) or scale<=0:
            raise ValueError("Invalid size factor")
        gmsh.option.setNumber("Mesh.MeshSizeFactor",scale)
        mesh.generate(3)
        tags,_ = mesh.getElementsByType(4)
        q = mesh.getElementQualities(tags,"minSICN")
        volumes = mesh.getElementQualities(tags,"volume")
        if not len(tags) or not np.all(q>0) or not np.all(volumes>0):
            raise ValueError("Empty, inverted or degenerate mesh")
        for c in cylinders:
            curves = model.getBoundary([(2,c["face"])],oriented=False)
            c["arc_segments"] = [len(mesh.getElementsByType(1,k)[0])
                                  for d,k in curves if model.getType(d,k)=="Circle"]
        out.mkdir(parents=True,exist_ok=True)
        gmsh.option.setNumber("Mesh.MshFileVersion",2.2)
        gmsh.option.setNumber("Mesh.Binary",1)
        gmsh.write(str(out/"mesh.msh"))
        data = meshio.read(out/"mesh.msh")
        if not set(groups).union({"solid"}).issubset(data.field_data):
            raise RuntimeError("MSH group loss")
        meshio.write(out/"mesh.vtu",data)
        check = meshio.read(out/"mesh.vtu")
        for obj in (data,check):
            if len(obj.cells_dict["tetra"])!=len(tags):
                raise RuntimeError("Tet4 count mismatch")
        report = dict(source=source.name,dimensions_mm=spans.tolist(),global_mm=size,size_factor=scale,
            cylinders=cylinders,faces=groups,features=features,
            thresholds_mm=dict(wall=wall,gap=gap,bevel=bevel),
            physical_ids={k:int(v[0]) for k,v in data.field_data.items()},
            nodes=len(data.points),tet4=len(tags),min_SICN=float(q.min()),
            mean_SICN=float(q.mean()),cad_mm3=cad,mesh_mm3=float(volumes.sum()),
            volume_error_pct=float(abs(volumes.sum()/cad-1)*100))
        if strategy:
            report["strategy"]=strategy
        (out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
        return report
    finally:
        gmsh.finalize()


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path,nargs="?")
    ap.add_argument("--out",type=Path)
    ap.add_argument("--size",type=float,help="global size in mm")
    ap.add_argument("--view",action="store_true")
    ap.add_argument("--wall",type=float,default=3.)
    ap.add_argument("--gap",type=float,default=2.)
    ap.add_argument("--bevel",type=float,default=5.)
    ap.add_argument("--preview",action="store_true")
    ap.add_argument("--case",type=Path)
    ap.add_argument("--plan-only",action="store_true")
    args = ap.parse_args()
    if args.source is None:
        from tkinter import Tk, filedialog
        root = Tk()
        root.withdraw()
        chosen = filedialog.askopenfilename(title="AI Meshing | Import STEP",
            filetypes=[("STEP solid","*.step *.stp *.STEP *.STP")])
        root.destroy()
        if not chosen:
            raise SystemExit(0)
        args.source = Path(chosen)
        if not args.preview:
            args.view = True
    case = json.loads(args.case.read_text(encoding="utf-8-sig")) if args.case else None
    if args.case and not isinstance(case,dict):
        ap.error("Expected case object")
    folder = args.out or Path("step_results")/(args.source.stem+("_"+args.case.stem if args.case else ""))
    report = generate(args.source,folder,args.size,args.wall,args.gap,args.bevel,case,args.plan_only)
    print(json.dumps(report,indent=2))
    if args.plan_only:
        raise SystemExit
    if args.view or args.preview:
        from mesh_viewer import Viewer
        if args.preview:
            from feature_view import preview
            preview(folder,report)
            v = Viewer(folder/"mesh.vtu",True)
            try:
                v.toggle_quality()
                v.toggle_edges()
                for mode,name in enumerate(["full","clip","section"]):
                    v.display(mode)
                    v.window.screenshot(folder/(name+".png"))
                v.toggle_quality()
                v.toggle_edges()
                v.display(1)
                v.window.screenshot(folder/"quality.png")
            finally:
                v.window.close()
        if args.view:
            Viewer(folder/"mesh.vtu").window.show()

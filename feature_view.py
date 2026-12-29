"""Color actual STEP surface triangles by detected features."""
import meshio
import numpy as np
import pyvista as pv

COLORS = dict(through_hole="#0076c8",blind_hole="#f27919",fillet="#079875",
              chamfer="#b7449c",thin_wall="#7359d6",narrow_gap="#dc3345")

def preview(folder,report):
    data = meshio.read(folder/"mesh.msh")
    tags = data.cell_data_dict["gmsh:physical"]["triangle"]
    tri = data.cells_dict["triangle"]
    surface = pv.PolyData(data.points,np.column_stack([np.full(len(tri),3),tri]))
    ids = {tag:report["physical_ids"][label] for label,tag in report["faces"].items()}
    rgb = np.tile(np.array([204,218,230],dtype=np.uint8),(len(tri),1))
    p = pv.Plotter(off_screen=True,window_size=(1500,960))
    try:
        p.set_background("#f7fafc")
        items = report["features"]
        for item in items:
            kind = item["kind"]
            mask = np.isin(tags,[ids[t] for t in item["faces"]])
            color = COLORS[kind]
            rgb[mask] = pv.Color(color).int_rgb
            if kind=="narrow_gap":
                p.add_mesh(pv.Sphere(radius=item["width_mm"]*.42,center=item["position_mm"]),color=color)
        surface.cell_data["feature"]=rgb
        p.add_mesh(surface,scalars="feature",rgb=True,ambient=.55,diffuse=.45)
        p.add_text("STEP    /    GEOMETRIC FEATURES",position="upper_left",color="#19364c",font_size=14)
        p.add_text(f"{len(items)} detected    |    mm",position="upper_right",font_size=13,color="#19364c")
        for j,(k,c) in enumerate(COLORS.items()):
            count=sum(i["kind"]==k for i in items)
            p.add_text(k.replace("_"," ").title()+f"  ({count})",position=(30+j*245,30),
                       font_size=11,color=c)
        p.view_vector((.32,-1,.95),viewup=(0,0,1))
        p.enable_parallel_projection()
        p.reset_camera()
        p.camera.zoom(1.04)
        p.screenshot(folder/"features.png")
    finally:
        p.close()

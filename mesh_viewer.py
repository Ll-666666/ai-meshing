"""Tet4 inspection and section viewer. Units follow the input coordinates."""
import argparse
from pathlib import Path
import numpy as np
import pyvista as pv
from vtkmodules.vtkRenderingCore import vtkCellPicker, vtkTextActor

DEFAULT = Path(__file__).resolve().parent / "plate" / "refined.vtu"


def metrics(grid):
    """Signed inverse condition number relative to a regular tetrahedron."""
    xyz = grid.points[grid.cells_dict[pv.CellType.TETRA]].astype(float)
    edges = xyz[:, 1:] - xyz[:, :1]
    volume = np.linalg.det(edges) / 6
    ref = np.linalg.cholesky((np.eye(3) + 1) / 2)
    jac = np.linalg.inv(ref) @ edges
    cof = np.cross(jac[:, [1, 2, 0]], jac[:, [2, 0, 1]])
    den = np.linalg.norm(jac, axis=(1, 2)) * np.linalg.norm(cof, axis=(1, 2))
    quality = np.divide(3*np.linalg.det(jac), den, out=np.zeros_like(den), where=den>0)
    return volume, quality


class Viewer:
    def __init__(self, path, offscreen=False):
        data = pv.read(path)
        self.ids = np.flatnonzero(data.celltypes == pv.CellType.TETRA)
        if not len(self.ids):
            raise ValueError("Expected a VTU with linear tetrahedra")
        self.grid = data.extract_cells(self.ids)
        self.grid.clear_data()
        self.vol, self.q = metrics(self.grid)
        self.grid.cell_data["tet"] = np.arange(len(self.ids))
        self.grid.cell_data["SICN"] = self.q
        self.bounds = np.asarray(self.grid.bounds).reshape(3, 2)
        self.surface = self.grid.extract_surface(algorithm="dataset_surface")
        self.axis, self.pos, self.mode, self.flip = 2, .5, 0, False
        self.quality, self.edges, self.selected = True, False, None
        self.parts = {}
        self.window = p = pv.Plotter(off_screen=offscreen, window_size=(1440, 900),
            shape=(1,2), col_weights=[24,76], border=False, title="AI Meshing  |  0.2.0")
        p.subplot(0,0)
        self.panel = p.renderer
        p.set_background("#102639",all_renderers=False)
        self.labels = {}
        p.subplot(0,1)
        self.scene = p.renderer
        p.set_background("#f3f7fa",all_renderers=False)
        p.add_axes()
        p.add_text(f"{path.stem}    /    {len(self.ids):,} Tet4",
                   position="upper_left", font_size=11, color="#14394d")
        self.slider = p.add_slider_widget(self.move, [1,99], value=50,
            title="Plane (%)", pointa=(.34,.12), pointb=(.78,.12),
            color="#176276", interaction_event="always", fmt="%.1f")
        self.buttons = [
            ("Full",lambda:self.display(0)), ("Clip",lambda:self.display(1)),
            ("Section",lambda:self.display(2)), ("X",lambda:self.select(0)),
            ("Y",lambda:self.select(1)), ("Z",lambda:self.select(2)),
            ("SICN",self.toggle_quality), ("Edges",self.toggle_edges),
            ("Flip",self.reverse), ("Worst",self.worst), ("Clear",self.clear),
            ("Reset",self.reset)]
        for key,(_,action) in zip("123xyzkefwcr",self.buttons):
            p.clear_events_for_key(key)
            p.add_key_event(key,action)
        p.iren.add_observer("LeftButtonPressEvent", self.press, interactor_style_fallback=False)
        p.iren.add_observer("LeftButtonReleaseEvent", self.release)
        self.start = None
        self.slider.GetRepresentation().SetMinimumValue(0)
        self.slider.GetRepresentation().SetMaximumValue(100)
        self.reset()

    def label(self,key,x,y,text,size=15,color="#edf6ff",button=None):
        if key not in self.labels:
            actor = vtkTextActor()
            actor.GetPositionCoordinate().SetCoordinateSystemToNormalizedViewport()
            actor.SetPosition(x,y)
            self.panel.AddViewProp(actor)
            self.labels[key] = actor
        actor = self.labels[key]
        actor.SetInput(text)
        prop = actor.GetTextProperty()
        prop.SetFontSize(size)
        prop.SetColor(*pv.Color(color).float_rgb)
        prop.SetVerticalJustificationToCentered()
        if button is not None:
            prop.SetJustificationToCentered()
            prop.SetBackgroundColor(*pv.Color("#087c78" if button else "#29465e").float_rgb)
            prop.SetBackgroundOpacity(1)
            prop.SetFontFamilyToCourier()
            prop.BoldOn()

    def sidebar(self):
        self.label("logo",.07,.946,"AI MESHING   /   0.2",22)
        self.label("view",.07,.877,"VIEW   /   CUT AXIS",14,"#72dfd3")
        active = {self.mode,3+self.axis}
        if self.quality: active.add(6)
        if self.edges: active.add(7)
        if self.flip: active.add(8)
        for i,(name,_) in enumerate(self.buttons):
            self.label(i,(i%3+.5)/3,.82-.061*(i//3),f" {name:^7} ",16,button=i in active)
        self.label("stats",.07,.55,"SICN    /    ALL TETRAHEDRA",14,"#72dfd3")
        self.label("range",.07,.496,f"Min  {self.q.min():.4f}      Mean  {self.q.mean():.4f}")
        self.label("bad",.07,.454,f"Non-positive volume     {sum(self.vol<=0)}")
        self.label("pick",.07,.389,"CELL INSPECTOR",14,"#72dfd3")
        i = self.selected
        text = "Click a face or section to inspect.\nDrag to rotate. Wheel to zoom."
        if i is not None:
            text = (f"VTU cell ID    {self.ids[i]}\nSICN            {self.q[i]:.6f}\n"
                    f"Volume        {self.vol[i]:.6g} unit³\n\n"
                    "Vertices      X  /  Y  /  Z\n" +
                    "\n".join("  ".join(f"{c:8.3f}" for c in pt) for pt in self.grid.get_cell(i).points))
        self.label("info",.07,.245,text,15)
        self.label("hint",.07,.052,"1 / 2 / 3   View       K   Quality       Q   Exit",13,"#aac3d3")

    def press(self,*_):
        self.start = self.window.iren.get_event_position()
        x,y = self.start
        w,h = self.panel.GetSize()
        if 0<=x<w:
            self.start = None
            row = (.82-y/h)/.061
            if 0<=round(row)<4 and abs(row-round(row))<.39:
                self.buttons[round(row)*3+int(3*x/w)][1]()

    def release(self,*_):
        x,y = self.window.iren.get_event_position()
        if self.start and np.hypot(x-self.start[0],y-self.start[1])<4:
            self.pick(x,y)
        self.start = None

    def pick(self,x,y):
        picker = vtkCellPicker()
        picker.SetTolerance(.0001)
        picker.PickFromListOn()
        for actor,_ in self.parts.values():
            picker.AddPickList(actor)
        if picker.Pick(x,y,0,self.scene):
            for actor,obj in self.parts.values():
                if actor == picker.GetActor():
                    i = int(obj.cell_data["tet"][picker.GetCellId()])
                    self.highlight(i)
                    return i
        self.clear()

    def highlight(self,i):
        p = self.window
        self.selected = i
        p.remove_actor("chosen",render=False)
        if i is not None:
            cell = self.grid.extract_cells([i])
            cell.clear_data()
            p.add_mesh(cell,name="chosen",style="wireframe",line_width=5,
                       color="#e00085",lighting=False,pickable=False,reset_camera=False)
        self.sidebar()
        p.render()

    def clear(self):
        self.highlight(None)

    def worst(self):
        i = int(np.argmin(self.q))
        self.axis = 2
        lo, hi = self.bounds[2]
        self.pos = (self.grid.get_cell(i).center[2]-lo)/(hi-lo)
        self.slider.GetRepresentation().SetValue(self.pos*100)
        self.display(1)
        self.highlight(i)
        delta = np.asarray(self.grid.get_cell(i).center)-self.window.camera.focal_point
        self.window.camera.position = self.window.camera.position + delta
        self.window.camera.focal_point = self.grid.get_cell(i).center
        self.window.camera.zoom(4)
        self.window.render()

    def toggle_quality(self):
        self.quality = not self.quality
        self.display(self.mode,False)

    def toggle_edges(self):
        self.edges = not self.edges
        self.display(self.mode,False)
    def reset(self):
        self.quality,self.edges=True,False
        self.axis, self.pos, self.flip = 2, .5, False
        self.slider.GetRepresentation().SetValue(50)
        self.display(0)

    def move(self, value):
        self.pos = value / 100
        if hasattr(self, "slider"):
            self.display(self.mode or 1, self.mode == 0)

    def select(self, axis):
        self.axis = axis
        self.display(self.mode or 1)

    def reverse(self):
        self.flip = not self.flip
        self.display(1)

    def display(self, mode, orient=True):
        self.mode = mode
        p = self.window
        a = self.axis
        normal = np.eye(3)[a]
        origin = np.array(self.grid.center)
        origin[a] = self.bounds[a] @ [1-self.pos,self.pos]
        self.selected = None
        self.parts.clear()
        if "SICN" in p.scalar_bars:
            p.remove_scalar_bar("SICN",render=False)
        for name in ("shell","cut","chosen"):
            p.remove_actor(name, render=False)
        def draw(obj, name, face, edge):
            if obj.n_cells:
                opts = dict(color=face)
                if self.quality:
                    opts = dict(scalars="SICN", preference="cell", cmap="RdYlGn",
                        clim=(-1 if self.q.min()<0 else 0,1),
                        show_scalar_bar=False)
                actor = p.add_mesh(obj,name=name,show_edges=self.edges,**opts,
                           edge_color=edge, lighting=False, reset_camera=False, render=False)
                self.parts[name]=(actor,obj)
        if mode != 2:
            shell = self.surface
            if mode:
                shell = shell.clip(normal=normal, origin=origin, invert=not self.flip)
            draw(shell,"shell","#a6d8de","#214956")
        label = "FULL"
        if mode:
            self.cut = self.grid.slice(normal=normal, origin=origin)
            draw(self.cut,"cut","#ffbf64","#79401b")
            label = ("CLIP" if mode==1 else "SECTION") + f"   {'XYZ'[a]} = {origin[a]:.3f}"
            if not self.cut.n_cells:
                label += "   No intersection"
        p.add_text(label, position="upper_right", name="status", font_size=12,
                   color="#934611")
        if orient:
            direction = normal if mode==2 else np.array([.46,-1.,.84])
            if mode==1:
                direction[a] = abs(direction[a]) * (-1 if self.flip else 1)
            up = (0,1,0) if mode==2 and a==2 else (0,0,1)
            p.view_vector(direction, viewup=up)
            p.enable_parallel_projection()
            p.reset_camera(bounds=self.grid.bounds)
            p.camera.zoom(1.03)
        if self.quality and self.parts:
            p.add_scalar_bar(title="SICN",mapper=next(iter(self.parts.values()))[0].mapper,
                position_x=.25,position_y=.825,width=.50,height=.09,color="#14394d",
                fmt="%.2f",render=False)
        self.sidebar()
        p.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--test", action="store_true", help="render and check plate sections")
    args = parser.parse_args()
    v = Viewer(args.path, args.test)
    if not args.test:
        v.window.show()
        return
    try:
        def click(x,y):
            iren = v.window.iren.interactor
            iren.SetEventPosition(int(x),int(y))
            iren.InvokeEvent("LeftButtonPressEvent")
            iren.InvokeEvent("LeftButtonReleaseEvent")
        v.window.show(auto_close=False,interactive=False)
        w,h = v.panel.GetSize()
        click(w/2,.82*h)
        assert v.mode==1, v.mode
        v.reset()
        print("SICN",v.q.min(),v.q.mean(),v.vol.sum())
        assert np.allclose([v.q.min(),v.q.mean(),v.vol.sum()],
            [.2969148745,.7879777883,24607.77248697])
        for axis, expected in enumerate([200,450,5000-25*np.pi]):
            v.select(axis)
            print(axis, v.cut.area)
            assert np.isclose(v.cut.area, expected, rtol=.005)
            v.reverse()
            v.move(35)
            assert np.allclose(v.cut.points[:,axis], v.bounds[axis] @ [.65,.35],atol=1e-5)
            v.reset()
        for mode, name in enumerate(["full","clip","section"]):
            v.display(mode)
            v.window.render()
            x,y = v.scene.GetCenter()
            click(x+100,y)
            i = v.selected
            assert i is not None
            print(name,v.ids[i],v.q[i])
            if mode:
                assert v.grid.get_cell(i).bounds[4]<=2.5<=v.grid.get_cell(i).bounds[5]
            pixels = v.window.screenshot(args.path.with_name(args.path.stem+"_quality_"+name+".png"))
            assert pixels.std()>10
        v.toggle_quality()
        assert "SICN" not in v.window.scalar_bars
        v.toggle_edges()
        v.toggle_quality()
        v.worst()
        assert v.selected == np.argmin(v.q)
        v.window.screenshot(args.path.with_name(args.path.stem+"_worst.png"))
    finally:
        v.window.close()


if __name__ == "__main__":
    main()

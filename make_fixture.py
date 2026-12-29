"""Build the v0.4 benchmark. The detector only reads the exported STEP."""
from pathlib import Path
import gmsh as g

def build(path, rotated=False):
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    g.initialize()
    try:
        g.option.setNumber("General.Terminal",0)
        g.model.add("fixture")
        o = g.model.occ
        # A 100 x 60 x 12 base with an R6 corner and C3 bevel.
        pts = [o.addPoint(x,y,0) for x,y in
               [(6,0),(97,0),(100,3),(100,60),(0,60),(0,6)]]
        lines = [o.addLine(a,b) for a,b in zip(pts,pts[1:])]
        lines.append(o.addCircleArc(pts[-1],o.addPoint(6,6,0),pts[0]))
        face = o.addPlaneSurface([o.addCurveLoop(lines)])
        base = [p for p in o.extrude([(2,face)],0,0,12) if p[0]==3]
        ribs = [(3,o.addBox(20,y,12,60,w,18)) for y,w in [(38,2),(41.5,5)]]
        body,_ = o.fuse(base,ribs)
        holes = [(3,o.addCylinder(x,18,z,0,0,13-z,r))
                 for x,z,r in [(20,-1,5),(50,5,6),(80,-1,4)]]
        solid,_ = o.cut(body,holes)
        if rotated:
            o.rotate(solid,0,0,0,1,2,3,.61)
            o.translate(solid,-17,4,9)
        o.synchronize()
        g.write(str(path.resolve()))
    finally:
        g.finalize()

if __name__ == "__main__":
    build("examples/feature_fixture.step")

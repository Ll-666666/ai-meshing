"""Local analytic STEP feature recognition for single solids (mm)."""
from itertools import combinations
import numpy as np
from gmsh import model as m

def center(dim, tag):
    return np.array(m.occ.getCenterOfMass(dim,int(tag)))

def edges(s):
    return [e for _,e in m.getBoundary([(2,s)],oriented=False)]

def adjacent(s,e):
    return [int(t) for t in m.getAdjacencies(1,e)[0] if t!=s]

def normal(s,point):
    return m.getNormal(s,m.getParametrization(2,s,point))

def detect(solid, wall=3., gap=2., bevel=5.):
    if not all(np.isfinite(t) and t>0 for t in (wall,gap,bevel)):
        raise ValueError("Feature thresholds must be positive and finite")
    result = []
    planes = {}
    def add(kind,faces,point,**dims):
        result.append(dict(kind=kind,faces=faces,position_mm=np.round(point,6).tolist(),
                           **{k:round(float(v),6) for k,v in dims.items()}))

    for _,s in m.getEntities(2):
        if m.getType(2,s)=="Plane":
            c = center(2,s)
            planes[s] = (c,normal(s,c))
    for _,s in m.getEntities(2):
        if m.getType(2,s)!="Cylinder":
            continue
        uv = np.mean(m.getParametrizationBounds(2,s),axis=0)
        r = 1/abs(m.getCurvature(2,s,uv)[0])
        rims = [e for e in edges(s) if m.getType(1,e)=="Circle" and
                np.isclose(m.occ.getMass(1,e),2*np.pi*r)]
        if len(rims)==2:
            ends = [center(1,e) for e in rims]
            p = np.mean(ends,axis=0)
            if np.dot(m.getValue(2,s,uv)-p,m.getNormal(s,uv))>=0:
                continue
            caps = [i for i,e in enumerate(rims) if any(t in planes and
                    len(edges(t))==1 and np.isclose(m.occ.getMass(2,t),np.pi*r*r)
                    for t in adjacent(s,e))]
            if len(caps)<2:
                add("blind_hole" if caps else "through_hole",[s],p,
                    diameter_mm=2*r,depth_mm=np.linalg.norm(ends[0]-ends[1]))
            continue
        # A constant radius blend must meet two planar flanks tangentially.
        tangents = set()
        for e in edges(s):
            if m.getType(1,e)=="Line":
                for t in adjacent(s,e):
                    if t in planes and np.dot(normal(s,center(1,e)),planes[t][1])>.99999:
                        tangents.add(t)
        if len(tangents)==2:
            add("fillet",[s],m.getValue(2,s,uv),radius_mm=r)

    for s,(p,n) in planes.items():
        sides = [(e,t) for e in edges(s) if m.getType(1,e)=="Line"
                 for t in adjacent(s,e) if t in planes]
        for (a,u),(b,v) in combinations(sides,2):
            na,nb = planes[u][1],planes[v][1]
            if abs(na@nb)>1e-5 or min(na@n,nb@n)<.05:
                continue
            d = center(1,a)-center(1,b)
            legs = sorted([abs(d@na),abs(d@nb)])
            if 1e-6<legs[0] and legs[1]<=bevel+1e-6:
                add("chamfer",[s],p,leg1_mm=legs[0],leg2_mm=legs[1],
                    angle_deg=np.degrees(np.arctan2(*legs)))
                break

    # Opposing planar patches: check projection on trimmed faces and sample
    # the material along the connecting segment, including after rotation.
    for (s,(p,n)),(t,(q,k)) in combinations(planes.items(),2):
        if n@k>-.999999:
            continue
        dist = (q-p)@n
        material = dist<0
        if not 1e-6<abs(dist)<=(wall if material else gap)+1e-6:
            continue
        candidates = [p,q-dist*n]
        for tag,shift in [(s,0),(t,dist)]:
            candidates.extend(.85*center(1,e)+.15*center(2,tag)-shift*n for e in edges(tag))
        for x in candidates:
            if not (m.isInside(2,s,x) and m.isInside(2,t,x+dist*n)):
                continue
            if all(bool(m.isInside(3,solid,x+f*dist*n))==material for f in (.1,.5,.9)):
                add("thin_wall" if material else "narrow_gap",[s,t],x+.5*dist*n,
                    width_mm=abs(dist))
                break
    return result

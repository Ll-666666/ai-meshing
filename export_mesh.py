"""Export Gmsh Tet4 meshes with complete, disjoint exterior groups (mm)."""
from pathlib import Path
import json
import re
import numpy as np
import meshio

# Abaqus C3D4 S1=123 S2=142 S3=243 S4=341
SIDES = [[0,1,2],[0,3,1],[1,3,2],[2,3,0]]

def exterior(tets):
    from collections import Counter
    faces = tets[:,SIDES].reshape(-1,3)
    keys = [tuple(t) for t in np.sort(faces,axis=1)]
    counts = Counter(keys)
    if max(counts.values())>2:
        raise ValueError("Non-manifold tetrahedra")
    return {key:(i//4+1,i%4+1) for i,key in enumerate(keys) if counts[key]==1}

def read(path):
    m = meshio.read(path)
    if set(m.cells_dict)!={"triangle","tetra"}:
        raise ValueError("Expected triangle and linear Tet4 blocks only")
    x=m.points
    tet=m.cells_dict["tetra"]
    tri=m.cells_dict["triangle"]
    phys=m.cell_data_dict["gmsh:physical"]
    if not np.isfinite(x).all() or np.any(np.linalg.det(x[tet[:,1:]]-x[tet[:,0,None]])<=0):
        raise ValueError("Invalid coordinates or nonpositive Tet4")
    ext=exterior(tet)
    groups={}
    domains=[]
    for label,(tag,dim) in m.field_data.items():
        if not re.fullmatch("[A-Za-z][A-Za-z_0-9]{0,59}",label):
            raise ValueError("Unsupported group name: "+label)
        if dim==3:
            if not np.all(phys["tetra"]==tag):
                raise ValueError("Expected one solid")
            domains.append(label)
        elif dim==2:
            ids=tri[phys["triangle"]==tag]
            if not len(ids):
                raise ValueError(label)
            mapping=np.array([ext.pop(tuple(t)) for t in np.sort(ids,axis=1)])
            a,b,c=x[ids].transpose(1,0,2)
            area=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
            groups[label]=(ids,mapping,dict(name=label,physical=int(tag),count=len(ids),
                area=float(area.sum()),center=np.average((a+b+c)/3,axis=0,weights=area).tolist()))
    if ext or len(domains)!=1 or sum(len(v[0]) for v in groups.values())!=len(tri):
        raise ValueError("Missing domain or incomplete exterior")
    if len({k.lower() for k in m.field_data})!=len(m.field_data):
        raise ValueError("Ambiguous names")
    return x,tet,groups,domains[0]

def export(source,out):
    x,tet,groups,solid=read(source)
    out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    with (out/"mesh.mphtxt").open("w") as f:
        f.write(f"0 1\n1\n5 mesh1\n1\n3 obj\n0 0 1\n4 Mesh\n4\n3\n{len(x)}\n0\n")
        np.savetxt(f,x,fmt="%.17g")
        f.write("2\n")
        for name,conn,ids in [
            ("tri",np.vstack([v[0] for v in groups.values()]),
             np.concatenate([np.full(len(v[0]),i) for i,v in enumerate(groups.values(),1)])),
            ("tet",tet,np.ones(len(tet),int))]:
            f.write(f"3 {name}\n{conn.shape[1]}\n{len(conn)}\n")
            np.savetxt(f,conn,fmt="%d")
            f.write(f"{len(ids)}\n")
            np.savetxt(f,ids,fmt="%d")
    with (out/"mesh.inp").open("w") as f:
        f.write("*HEADING\nAI Meshing | mm\n*NODE\n")
        np.savetxt(f,np.column_stack((np.arange(1,len(x)+1),x)),fmt="%d, %.16g, %.16g, %.16g")
        f.write(f"*ELEMENT, TYPE=C3D4, ELSET={solid}\n")
        np.savetxt(f,np.column_stack((np.arange(1,len(tet)+1),tet+1)),fmt="%d, %d, %d, %d, %d")
        for name,(faces,owner,_) in groups.items():
            f.write(f"*NSET, NSET={name}\n")
            nodes=np.unique(faces)+1
            for i in range(0,len(nodes),16):
                f.write(", ".join(map(str,nodes[i:i+16]))+"\n")
            f.write(f"*SURFACE, TYPE=ELEMENT, NAME={name}\n")
            np.savetxt(f,owner,fmt="%d, S%d")
    with (out/"mesh.bdf").open("w") as f:
        f.write("$ AI Meshing | mm | mesh only, property 1 unassigned\nBEGIN BULK\n")
        for i,p in enumerate(x,1):
            f.write(f"GRID,{i},,"+",".join(f"{v:.15g}" for v in p)+"\n")
        for i,c in enumerate(tet+1,1):
            f.write(f"CTETRA,{i},1,"+",".join(map(str,c))+"\n")
        for i,(name,(faces,_,_)) in enumerate(groups.items(),1):
            f.write(f"$ SET1 {i} {name}\n")
            nodes=np.unique(faces)+1
            for j in range(0,len(nodes),7):
                f.write((f"SET1,{i}," if j==0 else "+,")+",".join(map(str,nodes[j:j+7]))+"\n")
        f.write("ENDDATA\n")
    meta=dict(units="mm",nodes=len(x),tet4=len(tet),solid=solid,
              bounds=[x.min(axis=0).tolist(),x.max(axis=0).tolist()],
              groups=[dict(index=i,**v[2]) for i,v in enumerate(groups.values(),1)])
    (out/"groups.json").write_text(json.dumps(meta,indent=2))
    java(out,meta)
    return meta

def java(out,meta):
    template=Path(__file__).with_name("ImportMesh.java.in").read_text(encoding="utf8")
    rows=[]
    for g in meta["groups"]:
        rows.append('    check("'+g["name"]+'", '+', '.join(map(str,[g["count"],g["area"],*g["center"]]))+');')
    code=template.replace("@CHECKS@","\n".join(rows)).replace("@DIR@",out.as_posix())
    for k in ("nodes","tet4","solid"):
        code=code.replace("@"+k+"@",str(meta[k]))
    (out/"ImportMesh.java").write_text(code,encoding="utf8")

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("--out",type=Path,default=Path("exports"))
    args=p.parse_args()
    result=export(args.source,args.out)
    print(result["nodes"],result["tet4"],len(result["groups"]))

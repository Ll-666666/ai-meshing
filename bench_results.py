"""Reduce COMSOL 6.2 Chinese batch logs and the 45 colocated samples."""
from pathlib import Path
import csv,json,re,statistics,sys
import numpy as np

ROOT=Path("exports/bench")
OUT=ROOT/"results"
def parse(folder):
    log=(folder/"run.log").read_text(encoding="utf8")
    dofs=iter(map(int,re.findall(r"求解的自由度数[：:]\s*(\d+)",log)))
    records={}
    # Windows PowerShell 5 Tee-Object uses UTF-16, PowerShell 7 uses UTF-8.
    raw = (folder/"output.txt").read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    for line in raw.decode(encoding).splitlines():
        toks=line.split()
        if not toks: continue
        op=toks[0]
        if op not in ("GRID","TIME","GLOBAL","STRESS","DONE"): continue
        name=toks[1]
        if op=="GRID":
            r=dict(name=name,tets=int(toks[2]),nodes=int(toks[3]),seconds=[])
        elif op=="TIME":
            r["seconds"].append(float(toks[2]))
            r["dof"]=next(dofs)
        elif op=="GLOBAL":
            top,hole,maximum,mean=map(float,toks[2:])
            assert abs(top*1e6-420)<.001 and abs(hole*1e6-216*np.pi)<4
            r.update(top_mm2=top*1e6,hole_mm2=hole*1e6,max_um=maximum*1000,down_um=mean*1000)
        elif op=="STRESS":
            values=json.loads(line[line.index("["):])
            assert len(values)==45 and np.isfinite(values).all()
            r.update(vm_MPa=float(np.mean(values)),samples=values)
        elif op=="DONE":
            r["median_s"]=statistics.median(r["seconds"])
            records[name]=r
    return records

def reduce(names,reference):
    OUT.mkdir(exist_ok=True)
    groups={}
    for name in names:
        batch=parse(ROOT/name)
        if name=="refs":
            batch={"native2p3":batch["native2p3"]}
        for key,v in batch.items():
            if key.startswith('ref') and v["tets"]==groups["native2p3"]["tets"]:
                raise ValueError("No change in reference mesh")
        groups.update(batch)
    ref=groups[reference]
    for r in groups.values():
        for key in ("max_um","down_um","vm_MPa"):
            r[key+"_pct"]=abs(r[key]/ref[key]-1)*100
        r["point_L2_pct"]=100*np.linalg.norm(np.subtract(r["samples"],ref["samples"]))/np.linalg.norm(ref["samples"])
        print(r["name"],r["tets"],r["dof"],*[round(r[k],6) for k in ("median_s","max_um","max_um_pct","down_um","vm_MPa","vm_MPa_pct","point_L2_pct")])
    (OUT/"records.json").write_text(json.dumps(dict(reference=reference,records=groups),indent=2))
    with (OUT/"comparison.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,[k for k in ref if k!="samples"],extrasaction="ignore")
        w.writeheader()
        w.writerows(groups.values())
    with (OUT/"probes.csv").open("w",encoding="utf-8-sig",newline="") as f:
        import itertools
        w=csv.writer(f)
        w.writerow(["x_mm","y_mm","z_mm",*groups])
        for i,xyz in enumerate(itertools.product([40,45,50,55,60],[38.25,38.5,38.75],[12.75,13,13.25])):
            w.writerow([*xyz,*[r["samples"][i] for r in groups.values()]])
    return groups

if __name__=="__main__":
    data=reduce(sys.argv[2:],sys.argv[1])

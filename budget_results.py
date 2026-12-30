"""Compare v0.7 trials with the frozen v0.6.1 numerical reference."""
import csv
import json
from pathlib import Path
import numpy as np
from bench_results import ROOT, parse


def recommend(cases):
    """Screen main meshes against v0.5 on both local metrics and both costs."""
    base = cases["plan0p2"]
    eligible = []
    for key in ("lean0p2", "trim0p2", "budget0p2"):
        if key not in cases:
            continue
        r = cases[key]
        if (r["vm_MPa_pct"] <= base["vm_MPa_pct"] and
                r["point_L2_pct"] <= base["point_L2_pct"] and
                r["tets"] < base["tets"] and r["median_s"] < base["median_s"]):
            eligible.append(key)
    return min(eligible, key=lambda k: (cases[k]["median_s"], cases[k]["tets"]), default="plan0p2")


def compare(batches):
    base = json.loads(Path("docs/bench/records.json").read_text())
    ref = base["records"][base["reference"]]
    cases = {k: base["records"][k] for k in ("native5p2","geo0p2","plan0p2")}
    for batch in batches:
        data = parse(ROOT/batch)
        for suffix, count in (("0p2",3), ("Fine0p2",1)):
            name = batch+suffix
            if name not in data or len(data[name]["seconds"]) != count:
                raise ValueError(f"Incomplete batch: {name}")
        cases.update(data)
    for name, r in cases.items():
        for key in ("max_um","down_um","vm_MPa"):
            r[key+"_pct"] = abs(r[key]/ref[key]-1)*100
        r["point_L2_pct"] = 100*np.linalg.norm(np.subtract(r["samples"],ref["samples"]))/np.linalg.norm(ref["samples"])
        print(name, r["tets"], r["dof"], r["seconds"], *[round(r[k],5) for k in
              ("max_um_pct","vm_MPa","vm_MPa_pct","point_L2_pct")])
        if "Fine" in name:
            coarse = cases[name.replace("Fine","")]
            print("step %",100*np.linalg.norm(np.subtract(coarse["samples"],r["samples"]))/np.linalg.norm(r["samples"]))
    return cases


if __name__ == "__main__":
    import sys
    cases = compare(sys.argv[1:] or ["trim"])
    print("Selected:", recommend(cases))
    out = Path("docs/budget")
    out.mkdir(exist_ok=True)
    (out/"records.json").write_text(json.dumps(cases, indent=2)+"\n")
    with (out/"comparison.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,[k for k in next(iter(cases.values())) if k!="samples"],extrasaction="ignore")
        writer.writeheader()
        writer.writerows(cases.values())
    with Path("docs/bench/probes.csv").open(encoding="utf-8-sig") as f:
        points = list(csv.reader(f))[1:]
    with (out/"probes.csv").open("w",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["x_mm","y_mm","z_mm",*cases])
        for i, point in enumerate(points):
            writer.writerow([*point[:3],*[r["samples"][i] for r in cases.values()]])

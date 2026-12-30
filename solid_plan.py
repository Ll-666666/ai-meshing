"""Deterministic, pre-solve linear statics sizing rules. All lengths in mm."""
import json
import numpy as np
from gmsh import model as m
from features import edges, adjacent, center

KINDS = ("through_hole","blind_hole","fillet","chamfer","thin_wall","narrow_gap")


def roots(features):
    # Bottom junctions of vertical walls with a horizontal support (global +Z).
    result = set()
    for item in features:
        if item["kind"] != "thin_wall":
            continue
        for face in item["faces"]:
            for e in edges(face):
                if m.getType(1,e)!="Line":
                    continue
                p = center(1,e)
                if p[2] >= item["position_mm"][2]-1e-6:
                    continue
                for t in adjacent(face,e):
                    if m.getType(2,t)=="Plane" and m.getNormal(t,[0,0])[2]>.999:
                        result.add(e)
    return sorted(result)


def plan(case, groups, features, cylinders, size):
    if set(case)-{"strategy"} != {"objective","loads","constraints","focus"}:
        raise ValueError("Expected objective, loads, constraints and focus")
    goal = case["objective"]
    if goal not in ("local_stress","displacement"):
        raise ValueError("Supported linear static goals: local_stress, displacement")
    stress = goal=="local_stress"
    compact = case.get("strategy","default") in ("root_budget","root_wide","root_narrow")
    if compact:
        if not stress or case["focus"] != ["thin_wall_root"]:
            raise ValueError("root_budget needs local_stress focused on thin_wall_root")
    elif case.get("strategy","default")!="default":
        raise ValueError("Unknown mesh strategy")
    rows = []
    def put(region,role,ids,h,reason,dim=2,inner=None,outer=None):
        if not ids:
            raise ValueError(f"No geometry matched {region}")
        h = min(size,float(h))
        rows.append(dict(region=region,role=role,dim=dim,ids=sorted(ids),mm=h,
            inner=h*.6 if inner is None else inner,
            outer=max(h*3,size*1.6) if outer is None else outer,reason=reason))

    def resolve(region):
        if region=="thin_wall_root":
            return 1, roots(features)
        if region in KINDS:
            return 2, sorted({s for f in features if f["kind"]==region for s in f["faces"]})
        if region in ("top","bottom","front","back","left","right"):
            return 2,[v for k,v in groups.items() if k.split("_")[0]==region]
        if region.startswith("face:"):
            s = int(region[5:])
            return 2,[s] if s in groups.values() else []
        if region.startswith("edge:"):
            e = int(region[5:])
            return 1,[e] if (1,e) in m.getEntities(1) else []
        raise ValueError(f"Unknown region {region}")

    for c in cylinders:
        s,r = c["face"], c["radius_mm"]
        kind = next((f["kind"] for f in features if s in f["faces"]),"cylinder")
        if compact:
            put(kind,"geometry",[s],2*c["target_mm"],"非关注曲面按圆周 32 等分，缩短过渡带",2,.1*r,1.2*r)
        else:
            put(kind,"geometry",[s],c["target_mm"],"保留圆周 64 等分的曲率控制",2,.2*r,1.8*r)
    for item in features:
        kind = item["kind"]
        if kind=="thin_wall":
            n = 3 if stress and not compact else 2
            put(kind,"geometry",item["faces"],item["width_mm"]/n,
                f"薄壁两侧控制尺寸，按厚度的 1/{n} 起步；不保证实际层数")
        if kind=="chamfer":
            put(kind,"geometry",item["faces"],item["leg1_mm"]/2,
                "短边退距的一半，保留倒角轮廓")
        if kind=="narrow_gap":
            put(kind,"geometry",item["faces"],size,
                "单实体静力学无接触条件，空隙不填充单元，共用壁面取更细规则")

    for entry in case["loads"]:
        region = entry["region"]
        dim,ids = resolve(region)
        if entry["type"] not in ("distributed_force","pressure","line_force"):
            raise ValueError("Unsupported load type")
        if dim != (1 if entry["type"]=="line_force" else 2):
            raise ValueError("Load dimension mismatch")
        if set(entry)-{"type","region","direction","magnitude"}:
            raise ValueError("Unknown load parameter")
        if "direction" in entry:
            vec = np.asarray(entry["direction"],float)
            if vec.shape!=(3,) or not np.isfinite(vec).all() or not np.linalg.norm(vec):
                raise ValueError("Expected nonzero 3D load direction")
        if entry["type"]=="pressure":
            factor = 2 if stress else 1.5
            reason = "压力作用面，细化面载荷离散"
        else:
            factor = 4 if dim==1 else (3 if stress else 2)
            reason = "力的传入区域，细化载荷分布；检查载荷边缘峰值"
        put(region,"load",ids,size/factor,reason,dim)
    for entry in case["constraints"]:
        if set(entry)!={"region","type"} or entry["type"] not in ("fixed","roller"):
            raise ValueError("Expected fixed or roller constraint")
        region = entry["region"]
        dim,ids = resolve(region)
        for s in ids:
            c = next((c for c in cylinders if dim==2 and s==c["face"]),None)
            ref = c["target_mm"]*(1.6 if compact else 1) if c else size/2
            fixed = entry["type"]=="fixed"
            put(region,"support",[s],ref*(.8 if fixed and stress else 1),
                "固定区域传递反力，约束边缘可能奇异" if fixed else "滚动支承处加密，检查法向反力",dim)
        if not ids:
            raise ValueError(f"No geometry matched {region}")
    for region in case["focus"]:
        dim,ids = resolve(region)
        h = size/(6 if stress else 3)
        if region=="thin_wall_root":
            h = min(h,min((f["width_mm"] for f in features if f["kind"]=="thin_wall"),default=size)/(5 if stress else 3))
        for c in cylinders:
            if dim==2 and c["face"] in ids:
                h = min(h,c["target_mm"]*.7)
        if compact:
            if case["strategy"]=="root_budget":
                put(region,"focus",ids,h*.8,"筋根边附近保留细网格，缩短向底板的过渡距离",dim,2.2*h,1.35*size)
                continue
            if case["strategy"]=="root_narrow":
                put(region,"focus",ids,h*.85,"缩窄筋根细化带，沿根部直边控制应力梯度",dim,1.6*h,1.35*size)
                continue
            put(region,"focus",ids,h*.8,"沿筋根保留精细带，覆盖邻近应力采样区",dim,3.5*h,2*size)
            continue
        put(region,"focus",ids,h,"关注局部应力梯度，尖角处应检查距角点固定距离的应力" if stress
            else "关注位移，适度细化以检查刚度响应",dim)
    covers = {}
    for label,s in groups.items():
        active=[i for i,r in enumerate(rows) if r["dim"]==2 and s in r["ids"]]
        covers[label]=dict(face=s,direct_mm=min([size]+[rows[i]["mm"] for i in active]),rules=active)
    return dict(case=case,global_mm=size,faces=covers,rules=rows,
        default_reason="其余区域沿用几何基准尺寸，避免全域加密。各场叠加取小值。")


def explain(strategy):
    case = strategy["case"]
    lines = ["# 线弹性静力学初始网格方案", "",
             "目标为"+("局部应力" if case["objective"]=="local_stress" else "整体位移")+
             f"，全局参考尺寸 {strategy['global_mm']:.3f} mm。"+strategy["default_reason"],
             "", "载荷与约束用于定位网格区域，尚未执行力学求解。方向和大小仅作记录。",
             "", "```json",json.dumps(case,indent=2,ensure_ascii=False),"```","",
             "| 规则 | 区域 | 几何编号 | 目标 mm | 理由 |","|---|---|---|---:|---|"]
    for i,r in enumerate(strategy["rules"]):
        entity = "面" if r["dim"]==2 else "边"
        lines.append(f"| {i} | {r['region']} | {entity} {r['ids']} | {r['mm']:.3f} | {r['reason']} |")
    lines += ["","## 各面的直接尺寸控制","","邻近边、面和过渡场可能进一步减小尺寸。",
              "","| 名称 | 面 | 目标 mm | 规则编号 |","|---|---|---:|---|"]
    for name,f in strategy["faces"].items():
        lines.append(f"| {name} | {f['face']} | {f['direct_mm']:.3f} | {f['rules'] or '全局'} |")
    return "\n".join(lines)+"\n"


def install(rows):
    f=m.mesh.field
    fields=[]
    for row in rows:
        d=f.add("Distance")
        f.setNumbers(d,"CurvesList" if row["dim"]==1 else "SurfacesList",row["ids"])
        f.setNumber(d,"Sampling",100 if row["dim"]==2 else 300)
        t=f.add("Threshold")
        for key,v in dict(InField=d,SizeMin=row["mm"],SizeMax=row["global_mm"],
                          DistMin=row["inner"],DistMax=row["outer"]).items():
            f.setNumber(t,key,v)
        fields.append(t)
    return fields

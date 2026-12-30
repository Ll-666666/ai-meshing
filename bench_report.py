from bench_results import OUT
import json
import numpy as np

def diff(a,b):
    return 100*np.linalg.norm(np.subtract(a,b))/np.linalg.norm(b)

d=json.loads((OUT/"records.json").read_text())
data=d["records"]
ref=d["reference"]
seqs={"COMSOL 物理场控制":["native5p2","native4p2","native3p2","native2p2","native1p2"],
      "v0.4 几何驱动":["geo1500p2","geo0p2","geo800p2"],
      "v0.5 工况规划":["plan1500p2","plan0p2","plan800p2"]}
lines=["# v0.6.1 双筋底板静力学对照实验","",
"COMSOL 6.2.0.290，单个线弹性实体。试验假设为 E = 210 GPa，ν = 0.30，密度 7850 kg/m³，不计重力。两个通孔的整个圆柱壁固定。两条筋顶面合计 420 mm²，均施加沿全局 −Z 的 1 MPa 面力，合力 420 N。盲孔未约束。计算前按空间范围匹配边界，并用积分核对加载和约束面积。",
"",
"主对比均采用二次位移插值。原生组从 STEP 重建，物理场控制尺寸从 5 到 1。外部组保留 v0.4 和 v0.5 的原始四面体，粗、细两档分别将 Gmsh 尺寸乘以 1.5、0.8。外部网格的曲面离散和原生 CAD 几何处理有差异。原始网格工况中的‘固定孔’约束和‘两筋顶面’载荷被重新绑定，名称和面号不作为判断依据。",
"",
"## 计算口径","",
"计时为单个静力学 study.run() 墙钟时间，含装配、求解等研究步骤，不含建模、划网、导入、后处理、存盘和软件启动。批处理指定 -np 4，串行运行。重复时清空解数据并取中位数。秒数受缓存和机器负载影响，档位间重复次数不同。原始测量在 records.json。",
"",
"最大位移取体域 solid.disp 的 MaxVolume，平均下挠取加载面 −w 的面积平均。距尖锐筋根 0.75～1.25 mm 处，用 X={40,45,50,55,60}、Y={38.25,38.50,38.75}、Z={12.75,13.00,13.25} mm 的笛卡尔积获得 45 个固定测点。报告 von Mises 应力算术平均值和整组相对 L2 差异，即差向量的二范数除以参考向量二范数；避免把尖角最大应力当作收敛量。",
"",
f"参考列采用 {ref}。p2、p3 表示二次、三次位移插值。ref 系列在独立 STEP 几何上采用尺寸等级 2，局部约束薄筋根部的边长。参考解属于数值估计，所有百分数仅描述离散解的相对差异。","",
"![收敛与耗时](convergence.png)",""]
for title,ids in list(seqs.items())+[("高阶交叉验证",[i for i in data if i.endswith("p3")])]:
    lines.extend(["## "+title,"","| 档位 | 四面体 | 自由度 | 秒 | 最大位移 μm | 位移差 % | 平均下挠 μm | 平均应力 MPa | 应力均值差 % | 应力 L2 差 % |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    vals=[data[i] for i in ids if i in data]
    for v in vals:
        lines.append("| {name} | {tets:,} | {dof:,} | {median_s:.2f} | {max_um:.6f} | {max_um_pct:.3f} | {down_um:.6f} | {vm_MPa:.6f} | {vm_MPa_pct:.3f} | {point_L2_pct:.3f} |".format(**v))
    if len(vals)>1:
        a,b=vals[-2:]
        msg="最后两档之间，最大位移变化 %.3f%%，平均应力变化 %.3f%%，应力向量相对变化 %.3f%%（分母取最后一档）。"%tuple(diff(a[k],b[k]) for k in ("max_um","vm_MPa","samples"))
        lines.extend(["",msg,""])
        print(title,msg)
(OUT/"report.md").write_text("\n".join(lines),encoding="utf8")

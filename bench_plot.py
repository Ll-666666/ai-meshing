"""Visualize actual batch results. No access to COMSOL required."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from bench_results import OUT
d=json.loads((OUT/"records.json").read_text())
results=d["records"]
ref=results[d["reference"]]
families=[("COMSOL", "#22598c",["native5p2","native4p2","native3p2","native2p2","native1p2"]),
          ("v0.4.0", "#bc5829",["geo1500p2","geo0p2","geo800p2"]),
          ("v0.5.0", "#008173",["plan1500p2","plan0p2","plan800p2"])]
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","DejaVu Sans"],
    "axes.unicode_minus":False,"axes.spines.top":False,"axes.spines.right":False,
    "axes.spines.left":False,"axes.spines.bottom":False,"text.color":"#19334a",
    "xtick.color":"#44576b","ytick.color":"#44576b","axes.labelcolor":"#44576b"})
fig,axes=plt.subplots(2,2,figsize=(13,8.2))
fig.subplots_adjust(top=.81,bottom=.105,wspace=.19,hspace=.55,left=.08,right=.975)
fig.text(.035,.928,"双加强筋底板  /  静力学网格收敛对比",fontsize=21,weight="bold")
fig.text(.035,.87,"两孔固定   ·   筋顶均布载荷 420 N   ·   二次位移插值   ·   实心大点为主对比网格",fontsize=11)
for ax,(key,title) in zip(axes.flat,[("max_um","最大位移  (μm)"),("vm_MPa","薄筋根部 45 点平均 von Mises 应力  (MPa)"),
                                    ("point_L2_pct","45 点应力相对 L2 差异  (%)"),("median_s","静力学研究耗时  (s)")]):
    ax.set_title(title,loc="left",pad=10,fontsize=12,weight="bold")
    for label,color,names in families:
        pts=[results[k] for k in names if k in results]
        ax.plot([i["tets"]/1000 for i in pts],[i[key] for i in pts],color=color,
                marker="o",mfc="white",lw=2,label=label)
        primary=pts[int(label!="COMSOL")]
        ax.scatter(primary["tets"]/1000,primary[key],s=70,color=color,zorder=4)
    if key in ("vm_MPa","max_um"):
        ax.axhline(ref[key],color="#576b7e",ls="--",lw=1.5,label="高阶参考")
    else:
        ax.set_ylim(bottom=0)
    ax.grid(axis="y",alpha=.3)
    ax.set_xlabel("四面体数（千）")
    ax.ticklabel_format(useOffset=False,axis="y")
fig.legend(*axes[0,0].get_legend_handles_labels(),loc="upper right",bbox_to_anchor=(.98,.955),ncol=4,frameon=False)
fig.savefig(OUT/"convergence.png",dpi=135)

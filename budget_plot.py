"""Visualize the frozen benchmark and selected v0.7 mesh."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

out = Path("docs/budget")
cases = json.loads((out/"records.json").read_text())
baseline = json.loads(Path("docs/bench/records.json").read_text())
ref = np.array(baseline["records"][baseline["reference"]]["samples"])
names = ["native5p2","geo0p2","plan0p2","trim0p2"]
labels = ["COMSOL","v0.4.0","v0.5.0","v0.7.0"]
colors = ["#71869a","#c67339","#276490","#008476"]
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","SimHei","DejaVu Sans"],
                     "axes.unicode_minus":False,"text.color":"#18334b","font.size":11})
fig = plt.figure(figsize=(12,7),layout="constrained")
grid = fig.add_gridspec(2,3,height_ratios=[1,1.4])
fig.suptitle("双加强筋底板   /   COMSOL 6.2 静力学实测",fontsize=19,weight="bold")
for i,(key,title,fmt) in enumerate([("tets","四面体数量",",d"),("median_s","研究耗时中位数（秒）",".2f"),
                                    ("point_L2_pct","45 点应力相对 L2 偏差（%）",".3f")]):
    ax = fig.add_subplot(grid[0,i])
    vals = [cases[k][key] for k in names]
    bars = ax.barh(labels,vals,color=colors,height=.55)
    ax.bar_label(bars,labels=[format(x,fmt) for x in vals],padding=4)
    ax.invert_yaxis()
    ax.set(xlim=(0,max(vals)*1.4),xticks=[],title=title)
    ax.spines[:].set_visible(False)
ax = fig.add_subplot(grid[1,:])
for k,label,color in zip(names,labels,colors):
    ax.plot(range(1,46),100*(cases[k]["samples"]/ref-1),".-",label=label,color=color)
ax.axhline(0,color="#39495a",lw=.7)
ax.legend(ncols=4,loc="upper center",bbox_to_anchor=(.5,1.17))
ax.set(xlabel="测点序号（按 CSV 顺序，每 9 点为同一 x 截面）",ylabel="相对高阶参考解的应力偏差（%）",xlim=(.5,45.5))
ax.grid(alpha=.16)
fig.savefig(out/"comparison.png",dpi=155)

---
name: solid-mesh-planner
description: 在 AI Meshing 项目中，根据用户给出的单实体 STEP、线弹性静力学目的、载荷、约束和关注区域规划并生成可解释的局部 Tet4 网格。适用于应力与位移对照，不用于求解应力、接触或动力学。
---

使用项目根目录的 step_mesh.py、solid_plan.py 和 examples/solid_case.json。若当前目录没有这些文件，定位 AI Meshing 项目后再执行。Windows 下使用 .venv/Scripts/python.exe。

从用户描述生成新的工况 JSON，保留原输入。示例只代表双筋测试板，不要给其他模型沿用示例工况。
- objective 取 local_stress（局部应力）或 displacement（整体位移）。loads 数组每项写 region 和 type（distributed_force、pressure 或 line_force），可记录 direction 三分量及 magnitude。constraints 每项写 region 和 type（fixed 或 roller）。focus 为区域字符串数组。未给的大小不补造。大小和方向仅作工况记录，线性场初始尺寸由载荷种类和作用位置驱动。
- 区域可用 through_hole、blind_hole、fillet、chamfer、thin_wall、narrow_gap 或全局极面 top/bottom/left/right/front/back，均匹配全部同类面。thin_wall_root 仅指竖直薄壁下方与水平承载面相接的直边。指定单处用 face:编号 或 edge:编号。编号是当前导入的 CAD 拓扑号，不是物理组编号。
- 对照用户的实体与工况，区域含糊时查看基准 report.json 的 faces、features 和特征图；仍不唯一时询问，尤其不能把单孔扩大为所有孔。缺载荷或约束时仅在用户要求部分计划时用空数组并声明缺失。

先执行 step_mesh.py 模型.step --case 工况.json --out 新目录 --plan-only。检查 plan.json 的 ids、dim（1 为边，2 为面）、mm 和 reason，关注约束与载荷冲突。说明背景尺寸、曲率控制、局部加密及几何过渡，多条规则取小值。仅请求规划时到此结束。

需要执行时去掉 --plan-only，可加 --preview。基准不带 --case，分目录存放。比较同一几何、同一单位与同一空间范围的实测边长、四面体数、SICN 和体积误差。compare_solid.py 仅用于内置双筋件与指定目录。分开描述目标尺寸和实测值。尖角或固定边界的峰值可能奇异；提示后续在固定物理位置做收敛验证。不得把尺寸场当作已施加的有限元边界条件或精度证明。

v0.7.0 可选策略仅用于 local_stress 且 focus 仅含 thin_wall_root 的工况。优先试算 examples/root_budget.json 中的 strategy=root_budget。它降低非关注曲面的圆周分辨率，按壁厚一半控制壁面，沿筋根设置窄细化带。需要更宽的细化带时可用 root_wide。省略 strategy 保留 v0.5.0 行为。固定孔边、圆角或壁面本身也是关注区域时，保留原策略。两种新策略都需要对具体模型核对局部应力和加密后的变化，不能从网格数量推断求解时间。

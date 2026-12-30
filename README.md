# AI Meshing

从 STEP 模型生成四面体网格，按静力学工况局部加密，导出到 COMSOL 等仿真软件。

## v0.7.0 筋根局部应力网格优化

**双加强筋底板实测中，中间档比 v0.5.0 少用 44.2% 的四面体，静力学研究耗时缩短 44.4%。** 筋根 45 个固定测点的 von Mises 应力相对 L2 偏差由 1.195% 降至 0.496%。最大位移偏差由 0.127% 增至 0.212%，因此这套策略适用于优先关注筋根应力的工况。

![COMSOL 6.2 四种网格的单元数、耗时、应力偏差及 45 个测点的逐点偏差曲线](docs/budget/comparison.png)

### 怎样把单元集中到筋根

1. **减少远处的单元。** 非关注圆柱面的圆周目标从 64 等分调至 32 等分，薄筋侧面的目标边长从壁厚的 1/3 放宽至 1/2。固定孔壁仍单独加密。
2. **扩大筋根附近的精细区域。** 推荐档沿两条筋根边将目标边长从 0.40 mm 降到 0.32 mm，保持该尺寸的半径由 0.24 mm 扩至 0.88 mm，向背景尺寸过渡的外半径从 5.33 mm 缩至 4.50 mm。上述数值为尺寸场目标。
3. **用求解结果筛选。** 分别比较根部平均应力偏差和 45 点应力向量相对 L2 偏差，防止正负偏差相互抵消。两项均不得超过 v0.5.0，单元数和耗时也必须同时下降。合格方案优先选耗时短的，若都不合格则保留 v0.5.0。

### 三种加密方案的筛选

| 方案（算例名） | 目标边长 / 精细区半径（mm） | 四面体 | 耗时（s） | 平均应力偏差 | 45 点 L2 偏差 | 判定 |
|---|---:|---:|---:|---:|---:|---|
| 宽带 budget | 0.32 / 1.40 | 118,631 | 26.55 | 0.021% | 0.289% | 耗时超过 22.70 s |
| 窄带 lean | 0.34 / 0.64 | 58,870 | 8.43 | 0.148% | 1.231% | 45 点偏差超过 1.195% |
| **中间档 trim** | **0.32 / 0.88** | **74,141** | **12.62** | **0.066%** | **0.496%** | **四项均通过** |

每个方案另做一次全局尺寸乘以 0.85 的加密复核。中间档加密至 121,918 个单元后，45 点偏差降至 0.367%，两档应力向量的相对变化为 0.595%（以加密档为分母）。这次复核只反映两档之间的变化。

### COMSOL 6.2 静力学实测

沿用下方 v0.6.1 双加强筋底板。两通孔壁全固定，两筋顶面沿 −Z 施加 1 MPa 面力（合计 420 N）。线弹性材料 E = 210 GPa，ν = 0.30，无重力。COMSOL 6.2.0.290 使用 4 核和二次位移插值。前三组取自历史实测，新主网格各求解三次。表中为 `study.run` 耗时中位数，包含装配，不含网格生成和后处理。跨批次耗时受机器负载及缓存影响。

| 网格 | 四面体 | 自由度 | 耗时（s） | 最大位移（μm） | 位移偏差 | 根部平均应力（MPa） | 平均应力偏差 | 45 点 L2 偏差 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| COMSOL 物理场控制·普通 | 5,383 | 28,131 | 1.59 | 2.179859 | 0.953% | 0.716635 | 6.877% | 7.692% |
| v0.4.0 几何驱动 | 92,299 | 431,055 | 17.45 | 2.197095 | 0.170% | 0.706220 | 5.323% | 6.780% |
| v0.5.0 智能规划 | 132,838 | 659,475 | 22.70 | 2.198023 | 0.127% | 0.669010 | 0.226% | 1.195% |
| **v0.7.0 中间档** | **74,141** | **374,541** | **12.62** | **2.196157** | **0.212%** | **0.670085** | **0.066%** | **0.496%** |

偏差均相对高阶数值参考解 `ref60p3`。两套高阶解的应力向量相差 2.930%，表中偏差不能直接视为真实误差。相对 v0.5.0，中间档最小 SICN 从 0.231 降至 0.157，体积偏差从 0.0023% 增至 0.0068%。筛选与评估使用同一模型和测点，其他模型或孔壁应力需要单独验证。

### 使用与原始数据

在 `local_stress` 工况下仅关注 `thin_wall_root` 时，使用 [示例配置](examples/root_budget.json) 中的 `strategy: root_budget` 启用中间档。省略该字段保留 v0.5.0 行为。

```powershell
python step_mesh.py examples/feature_fixture.step --case examples/root_budget.json --out step_results/root_budget
```

- [实验报告与复现命令](docs/budget/report.md) · [查看高清曲线](docs/budget/comparison.png)
- [九组结果汇总 CSV](docs/budget/comparison.csv) · [45 个测点坐标和应力 CSV](docs/budget/probes.csv) · [逐次耗时和采样值 JSON](docs/budget/records.json)
- [六组新增算例的 COMSOL 原始数值输出](docs/budget/raw.txt) · [历史基线及高阶参考解原始输出](docs/bench/raw.txt)

## v0.6.1 双加强筋底板静力学对比

**本例中，COMSOL 普通档求解最快，v0.5.0 原始网格的薄筋根部应力分布最接近高阶参考解。** 三种主网格的最大位移与参考值相差均小于 1%。如果关注局部应力，单看最大位移不足以判断网格是否已收敛。

![COMSOL 6.2 实测：最大位移、根部平均应力、45 点应力相对 L2 差异及静力学研究耗时](docs/bench/convergence.png)

实心大点标记三套主网格，空心点为其他尺寸档位，虚线为高阶数值参考。横轴为四面体数（千）。[打开原始曲线](docs/bench/convergence.png) · [完整实验报告](docs/bench/report.md)

### 测试工况

| 项目 | 统一设置 |
|---|---|
| 几何 | [双加强筋底板](examples/feature_fixture.step)，底板 100 × 60 × 12 mm，筋厚 2 和 5 mm，筋高 18 mm |
| 材料 | 各向同性线弹性，E = 210 GPa，ν = 0.30，密度 7,850 kg/m³，不计重力 |
| 约束 | Ø10 和 Ø8 两个通孔的整个圆柱壁固定，盲孔自由 |
| 载荷 | 两筋顶面共 420 mm²，沿全局 −Z 施加 1 MPa 均布面力，合力 420 N |
| 求解 | COMSOL 6.2.0.290，静力学研究，4 核，逐个模型串行运行。三组主对比均用二次位移插值 |
| 测点 | 薄筋内 X = 40、45、50、55、60，Y = 38.25、38.50、38.75，Z = 12.75、13、13.25 mm，组合为 45 点，避开尖角 |

### 计算精度与时间

参考模型在独立 STEP 几何上将薄筋根部目标尺寸设为 0.60 mm，使用三次位移插值，含 56,080 个四面体、821,403 个自由度。最大位移为 **2.200826 μm**，45 点平均 von Mises 应力为 **0.670525 MPa**。

| 主网格 | 四面体 | 自由度 | 最大位移 μm | 位移相对差 | 平均应力 MPa | 均值相对差 | 应力 L2 相对差 | 耗时中位数 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| COMSOL 物理场控制 · 普通 | 5,383 | 28,131 | 2.179859 | 0.953% | 0.716635 | 6.877% | 7.692% | 1.59 s |
| v0.4.0 几何驱动 | 92,299 | 431,055 | 2.197095 | 0.170% | 0.706220 | 5.323% | 6.780% | 17.45 s |
| v0.5.0 工况规划 | 132,838 | 659,475 | 2.198023 | 0.127% | 0.669010 | 0.226% | 1.195% | 22.70 s |

应力 L2 相对差为 45 点应力差向量的二范数除以参考向量二范数，能反映均值掩盖的局部偏差。与 v0.4.0 相比，v0.5.0 耗时增加约 30%，应力 L2 相对差从 6.780% 降至 1.195%。

计时仅覆盖 `study.run()` 的组装和求解等步骤，排除启动、导入、划网、后处理及保存。普通档三次用时为 2.67、1.52、1.59 s，v0.4.0 两次为 17.42、17.48 s，v0.5.0 两次为 25.85、19.56 s。其余档位各计时一次。三组规模不同，耗时还受缓存和负载影响。

### 网格收敛性

COMSOL 物理场控制从尺寸等级 5 细化至 1，共五档。外部网格按原尺寸的 1.5、1.0、0.8 倍生成三档。下表比较各组最后两档，变化率以更细一档为分母，与上表的高阶参考差异分开计算。

| 方法 | 最后两档四面体数 | 最大位移变化 | 平均应力变化 | 45 点应力向量变化 |
|---|---:|---:|---:|---:|
| COMSOL 物理场控制 | 38,711 → 175,707 | 0.141% | 1.099% | 6.104% |
| v0.4.0 几何驱动 | 92,299 → 178,014 | 0.091% | 0.866% | 4.242% |
| v0.5.0 工况规划 | 132,838 → 255,566 | 0.084% | 0.089% | 1.009% |

三组整体位移都趋于稳定，根部应力随细化的变化在 v0.5.0 中最小。由于细化比例和曲面近似不同，本实验不估算严格收敛阶。两套三次解的最大位移相差 0.014%，应力向量仍相差 2.930%。以上差异不能当作真实误差界。0.35 mm 三次网格因内存保护阈值未执行求解，未纳入统计。

### 原始实验数据

| 文件 | 内容 |
|---|---|
| [COMSOL 批处理输出摘录](docs/bench/raw.txt) | 13 组有效计算的边界选择、网格数、计时、位移和测点输出，剔除机器信息和未采用的试算 |
| [汇总 CSV](docs/bench/comparison.csv) | 11 组二次解和 2 组高阶解，含自由度、面积、时间及相对差异 |
| [固定测点 CSV](docs/bench/probes.csv) | 45 个 XYZ 坐标（mm）和各组等效应力（MPa） |
| [完整记录 JSON](docs/bench/records.json) | 逐次计时、应力数组、参考模型标识和分组统计 |

### 复现

需本机 COMSOL 6.2、STEP 导入与固体力学许可、中文批处理日志，以及 v0.4 和 v0.5 原始网格目录。先按下文 v0.5 步骤生成这两个目录。检查 bench.ps1 的安装路径与用户应用目录。以下步骤会更新同名结果。建议至少预留 15 GB 可用内存，逐条运行并检查每批成功。

```powershell
.\.venv\Scripts\python.exe bench_mesh.py
.\bench.ps1 -Name series
.\bench.ps1 -Name fine
.\bench.ps1 -Name refs
.\bench.ps1 -Name local
.\.venv\Scripts\python.exe bench_results.py ref60p3 series fine refs local
.\.venv\Scripts\python.exe bench_report.py
.\.venv\Scripts\python.exe bench_plot.py
```

结果保存于 exports/bench/results。native5p2、geo0p2、plan0p2 是主模型；geo1500p2 和 geo800p2 分别代表 v0.4 尺寸系数 1.5 和 0.8，plan 同理。机器、求解顺序、缓存和曲面近似都会影响结果。

用 Python 和 Gmsh 从单实体 STEP 生成四面体网格，根据静力学工况局部加密，并在三维查看器中检查网格质量。

## v0.6.0 多软件网格导出

**COMSOL 6.2 实测通过。** 双筋底板网格保存为 MPH 并重新打开后，22 个边界组和 1 个实体组均可按原名称选择。需要保留名称时，请使用下面的 COMSOL 批处理步骤生成 MPH。单独导入 MPHTXT 只保留分区编号。

| 目标软件 | 输出文件和分组 | 本次验证范围 |
|---|---|---|
| COMSOL 6.2 | `mesh.mphtxt` 保存分区，`AI_Meshing.mph` 保存命名选择 | 原生导入、保存、重新打开，另在副本中绑定固定约束和边界载荷 |
| Abaqus / CalculiX | `mesh.inp` 含 C3D4、实体 ELSET、边界 NSET 和 SURFACE | 回读坐标、单元连接、22 个节点集和 22 个单元面集合 |
| Nastran | `mesh.bdf` 含 GRID、CTETRA 和 SET1，名称写入注释 | 回读坐标、单元连接和 22 个节点集 |

INP 和 BDF 使用 meshio 及集合对照程序检查，尚未在对应求解器中实际导入。BDF 的属性号 1 待定义。输出为网格，求解前须补充材料、属性、载荷、约束和研究设置。

### 从 v0.5.0 工况网格复现

在 Windows PowerShell 中进入项目根目录，使用 Python 3.12。已有虚拟环境和示例网格时可从第 2 步开始。

```powershell
# 1. 安装依赖，生成双筋底板的工况网格
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe step_mesh.py examples/feature_fixture.step --case examples/solid_case.json --out step_results/stress

# 2. 导出 MPHTXT、INP、BDF 和分组信息，回读 INP 与 BDF
.\.venv\Scripts\python.exe export_mesh.py step_results/stress/mesh.msh --out exports/v060
.\.venv\Scripts\python.exe verify_export.py step_results/stress/mesh.msh exports/v060

# 3. 可选，需要本机 COMSOL 6.2 和有效许可。按安装位置调整 -Bin
.\comsol62.ps1 -Folder exports/v060 -Bin 'D:\COMSOL62\Multiphysics\bin\win64'
```

在 COMSOL 打开 `exports/v060/AI_Meshing.mph`，在组件的“定义”下查看显式选择。边界编号对照见同目录的 `boundaries.csv`。通用脚本输出纯网格模型，下述物理场绑定在独立测试副本中完成。

- **输入范围**　毫米制 Gmsh MSH，单实体、正体积 Tet4、完整且互不重叠的外表面三角形物理组。分组名称请使用字母开头的英文、数字及下划线，最长 60 字符。
- **批处理**　[PowerShell 脚本](comsol62.ps1) 编译[导出器](export_mesh.py)生成的 Java 文件，请仅在可信输出目录运行。默认暂存到 COMSOL 用户应用文件夹，可用 `-AppFiles` 指定已许可目录。保留暂存网格供重新构建，迁移机器后若需重导，请更新 Import 节点的文件路径。

### COMSOL 6.2.0.290 实际验证

测试使用 [v0.5.0 双筋底板](examples/feature_fixture.step)的[工况网格](docs/solid/report.json)。原生批处理的[首次导入结果](docs/export/ImportMesh.txt)与[保存后回读结果](docs/export/CheckMesh.txt)一致。

| 检查项 | 原始网格 | COMSOL 回读 |
|---|---:|---:|
| 外形尺寸（mm） | 100 × 60 × 30 | 100 × 60 × 30 |
| 节点 | 32,781 | 32,781 |
| 四面体 | 132,838 | 132,838 |
| 外表面三角形 | 42,848 | 42,848 |
| 边界分组 | 22 | 22 个同名选择 |
| 实体分组 | solid | solid |

[固体力学绑定记录](docs/export/validation.txt) 显示，`hole` 与 `hole_10` 成功绑定 Fixed，`top` 与 `top_22` 成功绑定 BoundaryLoad。此次检查了选区关联，未指定载荷数值或执行力学求解。

### 原始物理组与 COMSOL 边界映射

COMSOL 导入时重新编号。[Java 模板](ImportMesh.java.in) 根据三角形数量、总面积及面积加权中心逐组匹配，再按原名称建立选择。匹配不唯一、缺失或有多余分区时停止。下表编号仅适用于本次网格。可下载[原始分组 JSON](docs/export/groups.json)和[映射 CSV](docs/export/boundaries.csv)核对。

| 原始名称 | Gmsh 物理组 | COMSOL 边界 | 三角形数 | 面积（mm²） | 绑定测试 |
|---|---:|---:|---:|---:|---|
| `front` | 2 | 6 | 481 | 1092.000 | — |
| `cylinder` | 3 | 2 | 786 | 113.064 | — |
| `face_3` | 4 | 21 | 66 | 50.912 | — |
| `bottom` | 5 | 3 | 3644 | 5859.056 | — |
| `face_5` | 6 | 4 | 5880 | 5326.140 | — |
| `left` | 7 | 1 | 373 | 648.000 | — |
| `right` | 8 | 22 | 182 | 684.000 | — |
| `back` | 9 | 5 | 248 | 1200.000 | — |
| `hole` | 10 | 7 | 5774 | 376.920 | 固定约束 |
| `hole_10` | 11 | 18 | 7060 | 301.535 | 固定约束 |
| `hole_11` | 12 | 16 | 1800 | 263.816 | — |
| `face_12` | 13 | 8 | 197 | 36.000 | — |
| `face_13` | 14 | 11 | 6039 | 1080.000 | — |
| `face_14` | 15 | 9 | 6033 | 1080.000 | — |
| `face_15` | 16 | 19 | 225 | 36.000 | — |
| `face_16` | 17 | 12 | 93 | 90.000 | — |
| `face_17` | 18 | 15 | 486 | 1080.000 | — |
| `face_18` | 19 | 13 | 1670 | 1080.000 | — |
| `face_19` | 20 | 20 | 91 | 90.000 | — |
| `face_20` | 21 | 17 | 508 | 112.916 | — |
| `top` | 22 | 10 | 566 | 120.000 | 边界载荷 |
| `top_22` | 23 | 14 | 646 | 300.000 | 边界载荷 |

## v0.5.0 固体力学智能网格策略规划 Skill

[solid-mesh-planner](skills/solid-mesh-planner/SKILL.md) 根据线弹性静力学的分析目标、载荷、支承和关注区域生成分区网格方案。Codex 把自然语言整理为[工况 JSON](examples/solid_case.json)，[规划程序](solid_plan.py) 将区域匹配到 CAD 面或边，给出目标尺寸、过渡范围和理由。可先审阅方案，再生成 Tet4 网格。

![同一双筋底板 X=50 mm 截面，左为几何基准，右为局部应力规划，橙框为根部采样区](docs/solid/comparison.png)

**双筋底板实测**　固定两个通孔，两条加强筋顶面承受向下分布力，关注 2 mm 薄筋根部。上图左右采用相同截面和比例。根部采样区的单元边长中位数从 **3.333 mm 降至 0.856 mm**，全模型单元数增加 **43.9%**。

### 使用 Codex Skill

在项目根目录打开 Windows PowerShell，使用 Python 3.12 安装依赖。已有虚拟环境可跳过前两行。最后三行将 Skill 复制到个人技能目录，已有同名目录时保留原文件。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$skills = Join-Path $HOME '.codex\skills'
New-Item -ItemType Directory -Force $skills | Out-Null
if (!(Test-Path "$skills\solid-mesh-planner")) { Copy-Item -Recurse .\skills\solid-mesh-planner $skills }
```

在本项目打开新的 Codex 会话，输入以下示例请求。Skill 需要仓库里的 Python 程序。

> 使用 $solid-mesh-planner 分析 examples/feature_fixture.step。两个通孔固定，两条筋的顶面受向下分布力，重点关注薄筋根部的局部应力。先列出每个区域的目标尺寸和原因，再生成网格并和几何基准比较。

| 工况字段 | 可选输入与行为 |
|---|---|
| objective | local_stress 侧重局部应力，displacement 侧重整体位移 |
| loads | distributed_force 分布力、pressure 压力、line_force 线力 |
| constraints | fixed 固定、roller 滚动支承 |
| focus | 特征名、全局极面、指定的 face:编号 或 edge:编号 |

同类区域名匹配全部对应面。指定单处时请核实本次导入的 CAD 拓扑编号。thin_wall_root 仅适用于沿全局 Z 方向的薄筋与水平底面的直线交界。载荷种类和位置参与规划，方向和大小仅记录。本例未指定力的大小。

### 不使用 Codex 时复现实验

直接编辑工况 JSON 即可。以下命令在项目根目录执行，重复运行会覆盖对应输出目录中的同名文件。

```powershell
# 只生成方案，检查分区和尺寸
.\.venv\Scripts\python.exe step_mesh.py examples/feature_fixture.step --case examples/solid_case.json --out step_results/stress --plan-only
# 生成并预览工况网格
.\.venv\Scripts\python.exe step_mesh.py examples/feature_fixture.step --case examples/solid_case.json --out step_results/stress --preview
# 不传 --case，按 v0.4.0 规则生成几何基准
.\.venv\Scripts\python.exe step_mesh.py examples/feature_fixture.step
# 对比内置双筋件的两个输出目录
.\.venv\Scripts\python.exe compare_solid.py
```

在 `step_results/stress/` 查看 [中文方案](docs/solid/plan.md)、[规则参数](docs/solid/plan.json)、[网格报告](docs/solid/report.json) 和 [对比统计](docs/solid/comparison.json)。换成其他零件时，需调整 compare_solid.py 中的文件路径、截面与采样范围。

### 分区方案与实测图

| 区域 | 目标尺寸（mm） | 选择依据 |
|---|---:|---|
| 薄筋根部两条边 | 0.400 | 用户指定的局部应力关注区域 |
| 2 mm 薄壁两侧 | 0.667 | 以壁厚的三分之一作为初始尺寸 |
| Ø10 / Ø8 固定孔 | 0.393 / 0.314 | 在曲率控制基础上加密支承区域 |
| 两筋加载顶面 | 1.111 | 细化分布力传入区域 |
| 盲孔、R6 圆角 | 0.589 | 保持圆周 64 等分的曲率控制 |
| C3 倒角 | 1.500 | 按短边退距的一半保留轮廓 |
| 其余底板 | 3.333 | 维持全局参考尺寸 |

本工况未定义接触，筋间空隙不填充实体单元。重叠尺寸场取较小值，实际边长受邻近尺寸场及过渡区影响，目标尺寸不保证厚度方向的单元层数。

| [完整网格](docs/solid/full.png) | [三维剖切](docs/solid/clip.png) |
|---|---|
| ![双筋底板工况网格](docs/solid/full.png) | ![内部剖切](docs/solid/clip.png) |
| [独立截面](docs/solid/section.png) | [SICN 质量云图](docs/solid/quality.png) |
| ![双筋截面](docs/solid/section.png) | ![单元质量分布](docs/solid/quality.png) |

### v0.4.0 与 v0.5.0 网格对比

| 实测指标 | v0.4.0 几何基准 | v0.5.0 局部应力规划 |
|---|---:|---:|
| 节点数 | 20,372 | 32,781 |
| 四面体总数 | 92,299 | 132,838 |
| 根部采样区单元数 | 118 | 5,977 |
| 根部边长中位数（mm） | 3.333 | 0.856 |
| 薄壁采样区单元数 | 661 | 20,139 |
| 薄壁边长中位数（mm） | 3.343 | 1.051 |
| 最低 SICN | 0.224409 | 0.230867 |
| 平均 SICN | 0.781910 | 0.757783 |
| 体积相对误差 | 0.003124% | 0.002254% |

[统计脚本](compare_solid.py) 按四面体重心采样。两区的 X 范围均为 20～80 mm。根部取 Y=37～41、Z=11～13 mm，薄壁取 Y=38～40、Z=13～29 mm。每个四面体统计六条边，共享边按单元重复计入。

根部与薄壁的边长中位数分别下降约 74% 和 69%。最低 SICN 略升，平均 SICN 下降。此次仅验证了网格分布，未执行力学求解。尖角处应力可能奇异，建议在距角点固定距离的位置对比应力并做收敛检查。

## v0.4.0 双筋底板识别实测

![双筋底板上的两个通孔、一个盲孔、圆角、倒角、薄壁和筋间间隙](docs/features/features.png)

蓝色为通孔，橙色为盲孔，绿色为圆角，紫红色为倒角。紫色标出薄壁，红色标出间隙的相对壁面。薄壁与间隙共用的面显示为红色。

### 设计参数与识别结果

[建模脚本](make_fixture.py) 生成一块 100 × 60 × 12 mm 的底板和两条长 60 mm、高 18 mm 的加强筋。识别程序重新读取 [STEP 文件](examples/feature_fixture.step)，从几何数据独立计算下表结果。[原始报告](docs/features/report.json) 保留了各特征的位置、尺寸和几何面编号。

| 特征 | 原始设计 | STEP 识别结果 | 本次面编号 |
|---|---|---|---|
| 左通孔 | Ø10，贯穿 12 mm | Ø10，深 12 mm | 9 |
| 右通孔 | Ø8，贯穿 12 mm | Ø8，深 12 mm | 10 |
| 中间盲孔 | Ø12，深 7 mm | Ø12，深 7 mm | 11 |
| 左前圆角 | R6 mm | R6 mm | 2 |
| 右前倒角 | 两侧各 3 mm，45° | 3 × 3 mm，45° | 3 |
| 前筋薄壁 | 厚 2 mm | 厚 2 mm | 13、14 |
| 两筋间隙 | 净距 1.5 mm | 净距 1.5 mm | 13、18 |

**本例 7 处特征均与设计值吻合。** [回归测试](test_features.py) 还对旋转和平移后的副本逐项核对类型、位置和尺寸。面编号可能随导入顺序变化。上述结果仅适用于这组测试件。

### 网格和剖切效果

| [完整网格](docs/features/full.png) | [内部剖切](docs/features/clip.png) |
|---|---|
| ![完整三维网格](docs/features/full.png) | ![双筋内部剖切](docs/features/clip.png) |
| [独立截面](docs/features/section.png) | [SICN 质量云图](docs/features/quality.png) |
| ![两条筋的截面](docs/features/section.png) | ![剖面单元质量](docs/features/quality.png) |

本次生成 20,372 个节点、92,299 个 Tet4 单元。最低 SICN 为 0.2244，平均值为 0.7819。网格体积相对 CAD 体积的误差约为 0.00312%。

### 识别规则与适用范围

| 特征 | 测试件设计 | 识别依据 |
|---|---|---|
| 通孔 | Ø10、Ø8，各深 12 mm | 内凹完整圆柱面，两端无封底 |
| 盲孔 | Ø12，深 7 mm | 一端有平面圆盘封底 |
| 圆角 | R6 | 等半径圆柱过渡面与两平面相切 |
| 倒角 | 3 × 3 mm，45° | 连接两正交平面的斜平面，退距上限 --bevel 5 |
| 薄壁 | 2 mm | 平行反向面之间采样为材料，厚度上限 --wall 3 |
| 狭窄间隙 | 1.5 mm | 平行反向面之间采样为空，宽度上限 --gap 2 |

上限单位均为 mm。识别结果用于报告和预览，网格尺寸仍沿用 v0.3 的圆柱面加密规则。识别为几何候选，尚未覆盖分片孔壁、台阶孔、锥底盲孔、变半径圆角和曲面薄壁。复杂遮挡或很小的重叠区域可能导致采样漏判。网格质量和厚度方向分辨率需另行检查。

### 复现实验

按下方快速开始安装依赖后在 PowerShell 运行：

```powershell
.\.venv\Scripts\python.exe step_mesh.py examples/feature_fixture.step --preview
.\.venv\Scripts\python.exe -m pytest -q test_features.py test_step_mesh.py
```

输出在 `step_results/feature_fixture/`。查看 `features.png` 和 `report.json` 的 features 字段。每项包含几何面编号、代表位置（mm）和尺寸。孔以轴线中点定位，薄壁和间隙以采样线段中点定位。共享面的间隙色覆盖薄壁色，需要重新生成测试件时运行 `make_fixture.py`。

## 快速开始

在项目根目录使用 Windows PowerShell 和 Python 3.12。首次运行先创建虚拟环境并安装依赖。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe plate_mesh.py
.\.venv\Scripts\python.exe mesh_viewer.py
```

生成脚本会覆盖 `plate/` 下的同名输出，包括 STEP 几何、MSH 和 VTU 网格、对比图及质量统计。查看器默认打开加密网格。要对比均匀网格，运行 `.\.venv\Scripts\python.exe mesh_viewer.py plate/uniform.vtu`。

## v0.3.0 导入外部 STEP

![导入带孔平板后的剖切效果](docs/step/clip.png)

安装依赖后，无需运行示例建模脚本即可导入已有文件。在 PowerShell 中运行以下命令之一。

```powershell
# 选择文件，自动划分并打开查看器（需要 Tk）
.\.venv\Scripts\python.exe step_mesh.py
# 复现带孔平板示例，先用 plate_mesh.py 生成 plate.step
.\.venv\Scripts\python.exe step_mesh.py plate/plate.step --preview
# 指定全局尺寸（mm）及输出目录
.\.venv\Scripts\python.exe step_mesh.py "D:\CAD\bracket.stp" --size 2 --out step_results/bracket --view
```

默认写入 `step_results/<文件名>/`，同名结果会覆盖。MSH 2.2 保存物理组，VTU 用于查看，report.json 记录尺寸、分组及质量。使用 --preview 可另存四张截图。

仅支持单个封闭实体，导入单位统一为 mm。默认全局尺寸取轴对齐包围盒最长边的 1/30 和最短边的 1/3 中较小者。解析圆柱面按圆周 64 等分设置局部尺寸上限。hole 表示内凹圆柱面候选，不能据此判定通孔。旋转薄壁件、复杂曲面和小间隙需要复核尺寸与网格。装配体请先拆分。

### STEP 导入实测

将原来生成的 `plate/plate.step` 重新导入，全程未手动输入尺寸。程序读出 100 × 50 × 5 mm 的平板和半径 5 mm 的孔壁，将六个外表面与孔壁分别命名，另建一个实体组。全局目标尺寸为 1.667 mm，孔壁附近降至 0.491 mm。上下孔口各划分为 64 段。

![STEP 自动划分后的完整三维网格](docs/step/full.png)

| Z = 2.5 mm 的独立截面 | 同一剖切位置的 SICN 质量云图 |
|---|---|
| [![孔边加密向外逐渐过渡](docs/step/section.png)](docs/step/section.png) | [![截面颜色取自原始四面体的 SICN](docs/step/quality.png)](docs/step/quality.png) |

### 与原有网格对比

三次计算使用相同的平板尺寸。前两列来自 [直接建模报告](docs/step/direct.json)，最后一列来自 [STEP 导入报告](docs/step/imported.json)。

| 指标 | 直接建模 · 均匀 | 直接建模 · 孔边加密 | STEP 导入 · 自动加密 |
|---|---:|---:|---:|
| 节点数 | 6,651 | 10,410 | 10,395 |
| Tet4 单元数 | 25,041 | 42,533 | 42,417 |
| 上孔口分段数 | 19 | 64 | 64 |
| 最小 SICN | 0.262787 | 0.296915 | 0.297526 |
| 平均 SICN | 0.784581 | 0.787978 | 0.788132 |
| 网格体积（mm³） | 24,612.509792 | 24,607.772487 | 24,607.772360 |
| 体积相对误差 | 0.021168% | 0.001916% | 0.001916% |

与原有孔边加密网格相比，STEP 导入后少了 116 个四面体（约 0.27%），孔口分段数相同，平均 SICN 相差约 0.00015。两次加密的几何离散精度接近。这个案例没有进行应力收敛验证。

复现时先运行 `plate_mesh.py`，再运行上面的 `--preview` 命令。使用 `.\.venv\Scripts\python.exe -m pytest -q test_step_mesh.py` 检查平板、偏置长方体及双实体拒绝逻辑。

## v0.2.0 交互查看器

![原始加密网格的三维 SICN 云图及左侧操作面板](docs/refined_quality_full.png)

以下截图均来自示例平板的 42,533 个一阶四面体。SICN 越接近 1，单元形状越接近正四面体。本例最小值为 **0.2969**，平均值为 **0.7880**。左侧统计覆盖全模型，色标用于比较单元形状，工程验收阈值需另行确定。

### 沿厚度剖开平板

选择 **Clip → Z**，将滑块拖到 50%，查看 Z = 2.5 mm 处的内部网格。截面颜色来自被切开的原始四面体。关闭 SICN 后，外表面显示为蓝色，切面显示为橙色。

![平板厚度中面剖切与质量云图](docs/refined_quality_clip.png)

### 在截面上拾取单元

选择 **Section** 正视切面，单击孔边的网格。紫红色线框标出对应的四面体，左侧显示原始 VTU 单元编号、SICN、有向体积及四个顶点坐标。编号从 0 开始，包含文件中的表面单元。示例长度单位为 mm，体积单位为 mm³。

![独立截面及选中单元的信息](docs/refined_quality_section.png)

### 定位最低质量单元

点击 **Worst**，查看器会穿过最低 SICN 单元的中心剖切并放大。此次生成的网格中，该单元位于孔边附近，VTU 编号为 49513。

![最低质量四面体的放大视图](docs/refined_worst.png)

## 操作速查

左键拖动旋转，中键拖动平移，滚轮缩放。将鼠标移到视图区可使用快捷键。

| 面板 | 快捷键 | 功能 |
|---|---|---|
| Full / Clip / Section | 1 / 2 / 3 | 完整模型、三维剖切、独立截面 |
| X / Y / Z、底部滑块 | X / Y / Z | 选择法向，拖动滑块调整剖面位置 |
| Flip | F | 切换保留侧 |
| SICN / Edges | K / E | 切换质量着色、网格边线 |
| Worst / Clear | W / C | 定位最低质量单元、清除选择 |
| Reset | R | 重置视图 |
| — | Q | 退出 |

## 复现测试

生成默认加密网格后运行以下命令。测试使用本例的固定参考值，校验三个中心截面积、SICN 和总体积，模拟面板及模型点击，并在 `plate/` 下保存四张 PNG。

```powershell
.\.venv\Scripts\python.exe mesh_viewer.py --test
```

查看器支持含一阶四面体的 VTU，混合网格只显示 Tet4 部分。内建平板由 plate_mesh.py 生成，外部模型使用 step_mesh.py。目前尚未接入自然语言规划。

![均匀网格与孔边加密网格](docs/comparison.png)

## 示例结果

平板尺寸 100 × 50 × 5 mm，中心通孔直径 10 mm。整体目标尺寸 1.67 mm，距孔壁 1 mm 内的目标尺寸约 0.49 mm，到 9 mm 处恢复整体尺寸。

| 网格 | Tet4 单元 | 上表面孔边分段 | 最小 SICN | 体积相对误差 |
|---|---:|---:|---:|---:|
| 均匀 | 25,041 | 19 | 0.263 | 0.0212% |
| 局部加密 | 42,533 | 64 | 0.297 | 0.00192% |

脚本检查单元体积和 SICN 是否为正，回读 MSH 与 VTU 核对四面体数量，并检查 MSH 边界名称。结果可能随平台变化。体积误差衡量几何离散精度，不能据此判断应力是否收敛。

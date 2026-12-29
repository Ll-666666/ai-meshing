# AI Meshing

用 Python 和 Gmsh 将单实体 STEP / STP 文件划分为四面体网格，并用交互式查看器检查截面和单元质量。**v0.4.0 新增六类几何特征识别**，可从几何面和相邻关系提取尺寸、位置与面编号。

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

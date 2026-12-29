# AI Meshing

用 Python 和 Gmsh 生成带孔平板的三维四面体网格，再用 PyVista 和 VTK 检查网格内部。**v0.2.0** 新增交互式查看器，支持动态剖切、质量云图、单元拾取和最低质量单元定位。

![带孔平板的三维 SICN 云图及左侧操作面板](docs/refined_quality_full.png)

## 快速开始

在项目根目录使用 Windows PowerShell 和 Python 3.12。首次运行先创建虚拟环境并安装依赖。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe plate_mesh.py
.\.venv\Scripts\python.exe mesh_viewer.py
```

生成脚本会覆盖 `plate/` 下的同名输出，包括 STEP 几何、MSH 和 VTU 网格、对比图及质量统计。查看器默认打开加密网格。要对比均匀网格，运行 `.\.venv\Scripts\python.exe mesh_viewer.py plate/uniform.vtu`。

## v0.2.0 实测效果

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

查看器支持含一阶四面体的 VTU，混合网格只显示 Tet4 部分。生成脚本目前仅支持内建的单孔平板，尚未接入自然语言规划或任意 STEP 导入。

![均匀网格与孔边加密网格](docs/comparison.png)

## 示例结果

平板尺寸 100 × 50 × 5 mm，中心通孔直径 10 mm。整体目标尺寸 1.67 mm，距孔壁 1 mm 内的目标尺寸约 0.49 mm，到 9 mm 处恢复整体尺寸。

| 网格 | Tet4 单元 | 上表面孔边分段 | 最小 SICN | 体积相对误差 |
|---|---:|---:|---:|---:|
| 均匀 | 25,041 | 19 | 0.263 | 0.0212% |
| 局部加密 | 42,533 | 64 | 0.297 | 0.00192% |

脚本检查单元体积和 SICN 是否为正，回读 MSH 与 VTU 核对四面体数量，并检查 MSH 边界名称。结果可能随平台变化。体积误差衡量几何离散精度，不能据此判断应力是否收敛。

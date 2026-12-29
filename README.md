# AI Meshing

用 Python 和 Gmsh 自动生成带孔平板的三维四面体网格。这个原型演示如何从圆柱面提取孔径，沿孔壁加密并向远处平滑过渡。当前仅支持脚本内建的单孔平板，尚未接入自然语言规划或任意 STEP 导入。

![均匀网格与孔边加密网格](docs/comparison.png)

## 运行

在 Windows PowerShell 中使用 Python 3.12。首次运行前安装依赖。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe plate_mesh.py
```

脚本会覆盖项目下 plate 目录中的同名输出。用 Gmsh 查看 uniform.msh 和 refined.msh，用 ParaView 打开对应的 VTU 文件。另有 plate.step、comparison.png 和质量统计 quality.json。

## 示例结果

平板尺寸 100 × 50 × 5 mm，中心通孔直径 10 mm。整体目标尺寸 1.67 mm，距孔壁 1 mm 内的目标尺寸约 0.49 mm，到 9 mm 处恢复整体尺寸。

| 网格 | Tet4 单元 | 上表面孔边分段 | 最小 SICN | 体积相对误差 |
|---|---:|---:|---:|---:|
| 均匀 | 25,041 | 19 | 0.263 | 0.0212% |
| 局部加密 | 42,533 | 64 | 0.297 | 0.00192% |

脚本检查单元体积和 SICN 是否为正，回读 MSH 与 VTU 核对四面体数量，并检查 MSH 边界名称。结果可能随平台变化。体积误差衡量几何离散精度，不能据此判断应力是否收敛。

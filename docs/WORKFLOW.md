# 从拆件到一体打印 / From parts to one print

## 1. 盘点与配准 / Inventory and registration

`inspect` 读取 build 与 component。生产扩展的外部引用按实例计数。样例已校验，39 件中 `54` 为替换手。`profiles/haimian/poses.json` 保存位姿、打印盘、对应部位、估计依据与残差。数组次序决定三角面标签，切勿按文件名随意重排。

源网格各自居中，打印时的旋转只能说明铺板方向。采用行向量 `p_world = p_local @ R + t`。新件先提取共面片与边界环，用面积、周长、圆柱轴线或矩形槽筛选。按轮廓对应点调用 `src/registration.py` 中的 `fit_landmarks`。复查接触法线反向、两实体分居接触面两侧、榫槽间隙和周边干涉。圆面通常无法锁定绕轴转角。对照片定位或无法唯一确定的位姿另行说明。

The profile stores transforms and residuals measured for the reference project. Build transforms describe plate orientation. The row-vector Kabsch helper fits corresponding landmarks with a proper rotation. It does not infer correspondences. Check penetration, contact normals and unresolved rotational degrees of freedom separately.

## 2. 形成单个实体 / Fusing a printable body

- `extract.py` 提取 39 个实例。`belt.py` 沿裤腰采样并按 159.658 mm 中心线长度截断。`model.py` 去除耳片打印辅助锥，应用已记录的刚体变换。握铲角度沿用成品参考近似位姿。
- `bridge.py` 用体素偏移生成内部连接体。`unite.py` 将原表面与连接体做实体并集。`clean.py` 修复局部退化与自交，按距离恢复零件标签。此步骤会改变打印副本的拓扑。
- `makeup.py` 在脸部局部细分三角面，添加参考图近似绘制的色区。`stabilize.py` 对居中、原坐标和打印盘坐标下的单精度网格复检。样例交付网格为 3,293,534 个三角面，单一连通体，无开边或自交。
- `targeted.py` 在第 158 层附近的握铲手指和第 258 层附近的头壳下缘设置局部支撑标记。坐标和范围仅适用于该模型。

A voxel-derived internal solid bridges assembly clearances. The mesh union, local repairs and paint refinement change topology in the printable copy. Original inputs remain untouched. The belt uses an equal-length sweep. Its shape and the spatula orientation are assembly approximations.

## 3. 配色、支撑与减塔 / Materials and support

`palette.py` 用实体色值映射不同模板的色号，读取混合组分及比例。`settings.py` 生成独立方案。PETG 版的实体第 6 项插入到虚拟材料之前，所以涂色 ID 也要同步移动。片内有 6 个混色项。基材顺序固定为 W、K、Y、M、C。

| 设定 / Setting | PETG 接触层 | 纯 PLA |
|---|---:|---:|
| 塔宽参数 / Tower width | 30 mm | 35 mm |
| 每次预挤出 / Prime volume | 5 mm³ | 5 mm³ |
| 支撑角度 / Threshold | 30° | 35° |
| 树枝直径与间距 / Branch diameter and spacing | 2 / 5 mm | 2.5 / 4 mm |
| 支撑顶部 Z 间距 / Top gap | 0 mm | 0.24 mm |
| 内部稀疏与实心速度 / Sparse and solid speed | 120 / 100 mm/s | 120 / 100 mm/s |

蜂鸟全局稀疏填充 15%，枝干 10%。试切发现，照搬约 3 mm 头部负体积会产生难取出的内部支撑。最终保留 10% 螺旋体填充和三圈墙。100% 的加速度系数、顶底密度与体积填充量是不同参数。

The hummingbird uses a negative part for its body and a modifier for the branch. The enclosed cavity trial trapped support. Both shipped profiles retain 10% gyroid. A smaller tower is not always cheaper. The 25 mm PETG trial used 156.88 g versus 149.37 g at 30 mm. If color transitions show defects, recheck priming and test the higher 10 mm³ setting.

## 4. 验收与公开预览 / Verification and publication

`verify.py` 校验返回码、警告、材料、层数、PETG 用途、试条颜色、ZIP 与内嵌 G-code。人偶逐层按 0.20 mm 栅格检查前一层模型和前两层支撑，使用约 0.4 mm 邻域。忽略最多四个像素的微点。路径图把圆弧近似成弦。该筛查无法证明全部悬垂、强度、颜色或拆支撑效果。

Use the actual output directory of a successful full slice. These scripts create public illustrations locally. Check the masking visually before staging files.

```powershell
python scripts/public_preview.py build/petg
python scripts/swatches.py build/petg
python scripts/check_release.py
```

不要上传 `build/`。其中的 3MF 缩略图和切片图可能包含完整面部、打印参数与用户输入。
Do not upload the build directory. Local projects and diagnostic images contain unmasked content and printer settings.

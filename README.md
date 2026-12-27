# 拼色成型 3MF CMYKW｜拆件拼装与一体打印

**3MF CMYKW · Parts in Color**
[中文](#zh) · [English](#en) · [Codex 接手说明](AGENTS.md) · [Gitee](https://gitee.com/horo/3mf-cmykw-assembly) · [GitHub](https://github.com/aguy1993/3mf-cmykw-assembly)

将分盘打印的零件按装配位姿还原，生成一个带逐面涂色、CMYKW 混色和支撑设置的 Bambu Studio 工程。
Reassemble a multi-plate 3MF into a single printable model with per-face colors, CMYKW mixes and support settings.

![分组爆炸图与一体打印预览，面部已遮挡 / Exploded groups and one-piece preview with face masking](docs/images/assembly.png)

*左图按部件组分开展示，右图为数字配色预览。示例源模型作者 CC，面部已用不含原始像素的色块遮挡。*
*Grouped components on the left and a digital color preview on the right. Source design by CC. The face area is replaced with synthetic tiles.*

<a id="zh"></a>

## 中文

**当前支持范围**　`inspect` 可读取常见的 Bambu 3MF 包结构。`build` 已适配 CC 的「海绵宝宝 × 拉布布完全拆件版」这一具体版本，使用经过核验的 39 组位姿。替换手单独保留，38 个在位部件形成一体打印网格。输入版本不同会停止，避免误套坐标。新模型请按[适配指南](docs/WORKFLOW.md)建立独立配置。

### 先选打印方案

| 方案 | 实体耗材 | 预计耗料 | 预计时长 |
|---|---|---:|---:|
| 原始一体打印基准 | 五色 PLA | 154.69 g | 12 h 25 min |
| `petg` 接触层版 | 五色 PLA + PETG Basic | 149.37 g | 12 h 19 min |
| `pla` 省料版 | 五色 PLA | 137.26 g | 11 h 36 min |
| `swatch` 六色试条 | 五色 PLA | 1.54 g | 21 min |

以上是本机 Bambu Studio 02.09.02.65、P3C 0.4 mm、纹理 PEI 板的切片估算，含支撑与擦拭塔。尚未验证实物颜色、强度和可拆性。程序只生成本地工程，不发送打印任务。

- 模型高 147.62 mm，常规层高 0.24 mm，615 层，三圈墙。内部保留 10% 螺旋体填充，避免封闭腔内残留支撑。
- 第 1 至 5 项依次为白、黑、黄、品红、青。`petg` 的第 6 项单独使用 PETG Basic，外部支撑树使用白色 PLA。只有五路 PLA 请选 `pla`，避免误用 PETG 的零顶间距。
- 工程色号需要按实机料槽映射。混色项由五种基础色组成，无需额外六卷料。先确认喷嘴、板材、耗材和预览，再决定是否打印。

![第365层头部稀疏填充与第157层握铲手指的PETG接触层 / Gyroid and PETG toolpaths](docs/images/paths.png)

*左图蓝色为稀疏填充。右图绿色为 PLA 支撑，粉色为 PETG 接触层。图中线段由本地切片路径生成，圆弧用弦近似。*

### 快速开始

在 Windows x64 和 Python 3.12 下验证。将有权使用的原工程放在 `inputs/model.3mf`，将[六份本地模板](docs/INPUTS.md)放入 `inputs/templates/`。只检查文件结构时只需 Python 标准库。每次构建使用新目录。

```powershell
python pipeline.py inspect --input inputs/model.3mf

python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m unittest discover -s tests -v

$studio = "C:\Program Files\Bambu Studio\bambu-studio.exe"
& $py pipeline.py swatch --templates inputs/templates --output build/swatch --slicer $studio
& $py pipeline.py build --input inputs/model.3mf --templates inputs/templates --mode petg --output build/petg --slicer $studio
& $py pipeline.py build --input inputs/model.3mf --templates inputs/templates --mode pla --output build/pla --slicer $studio
```

打开相应目录的 `result.3mf`。传入 `--slicer` 时，可查看 `slice/result.json`、人偶的 `slice/screen.json` 和打印路径图。省略该参数只生成可编辑工程。构建目录包含未遮挡的私有数据，请留在本地。

### 六色试条

![混色配方示意 / Six CMYKW recipes](docs/images/swatches.png)

青色斜端朝左，依次观察肤色、粉橘、金橙、珊瑚红、棕色和浅灰。试条尺寸 94 × 8 × 1.44 mm，共 6 层，中间两层有稀疏填充。图中比例为百分比，色块是软件预览。薄试样适合比较配方，曲面成品还需要实打确认。

<a id="en"></a>

## English

**Parts in Color** turns a supported multi-plate project into an editable Bambu Studio 3MF. The bundled profile replays 39 measured or documented poses for one specific CC design. It leaves out the spare hand and connects the other 38 components. The source hash must match. Other models need their own pose evidence, paint rules and validation targets.

### Running the project

1. Use Python 3.12 on Windows x64. The `inspect` command requires only the standard library. For a full build, provide your own [source files and templates](docs/INPUTS.md).
2. Run the PowerShell commands under [快速开始](#快速开始). Choose `petg` for PETG support interfaces or `pla` for the five-filament option. Use a fresh output directory for each run.
3. Open `result.3mf` as a project. Passing `--slicer` also runs local slicing and validation. Without it the result is an editable project only. No job is sent to a printer.

The reference model is 147.62 mm tall, with three walls, 10% gyroid infill and 615 layers at 0.24 mm. The section diagrams show infill in blue, PLA support in green and PETG interfaces in pink. The five PLA slots are white, black, yellow, magenta and cyan. The PETG preset requires a sixth independent material path. Match each material to your machine before printing.

The PETG version estimates **149.37 g and 12 h 19 min**. The PLA version estimates **137.26 g and 11 h 36 min**. The 1.44 mm swatch estimates **1.54 g and 21 min**. With the cyan bevel on the left, read the swatches from peach to gray. These are slicer estimates and digital previews. Physical strength, finish and color still require print tests.

### Development and licensing / 开发与授权

- [Workflow and validation / 改造与核验](docs/WORKFLOW.md)
- [Codex handoff / 自动化接手](AGENTS.md)
- [License / 许可证](LICENSE) · [Third-party material / 第三方资料](NOTICE.md)

Original code and documentation are available under the MIT License. Model rights, source photos, trademarks, third-party presets and designs remain with their owners. No source meshes, printer projects or G-code are distributed here.

原创代码和文档采用 MIT 许可证。第三方模型、照片、商标、预设及设计权利归各自权利人。仓库不分发原始网格、打印工程或 G-code。

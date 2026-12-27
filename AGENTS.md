# Codex 接手手册 / Codex handoff

先读 README、docs/INPUTS.md、docs/WORKFLOW.md 和 NOTICE.md。用户的模型与模板留在本地。
Start with those files. Keep all private inputs and generated outputs local.

## 已知模型

1. 在本地输入目录寻找用户提供的原件和六份模板。只通过参数引用，不移动原文件。运行 `python pipeline.py inspect --input <文件>`。核对 SHA-256、39 实例、8 盘与 `profiles/haimian/poses.json`。
2. 使用 Python 3.12 和 requirements.txt。执行 `python -m unittest discover -s tests -v`。先生成 `swatch`，再用独立的空目录执行 `build`。Windows 示例在 README。已有模板目录可直接作为 `--templates`。
3. 已确认有第六路 PETG 时用 `--mode petg`，只有 5 路 PLA 时用 `--mode pla`。有条件就用 `--slicer` 实际切片，核对 G-code、实体料、切片警告及逐层检查。只有可编辑工程时在报告中明确尚未切片。
4. 比较 `result.3mf`、`slice/result.json`、`slice/screen.json`、`publish.log` 和 `stabilize.log`。检查手指、握柄、眼部、领带、腰带、头部、支撑和首层。记录版本、变化、估时、耗材和实打状态。不要自动向设备发送作业。
5. 对外文档只使用 `scripts/public_preview.py` 和 `scripts/swatches.py` 生成并人工复核过的图片。不要在 Git 中加入原始 3MF、打印成品文件、材料预设、作者照片、未遮挡图片、临时日志、系统路径或登录凭据。提交前运行 `python scripts/check_release.py`。
6. 需要在两个仓库同步时，先检查 remote、远端分支和本地变更，使用普通推送并回读远端提交。维护者明确要求发布时才推送。

## 新模型

切换模型时新建独立 profile 和对应测试。保留旧案例。不要只改 SHA-256 跳过核验。先按组件路径、对象 ID 和实例枚举建立清单，读取打印盘归属和变换。用接触面、槽孔轴线或可复核的约束求解位姿。记录对称多解、残差、出处和近似件。颜色标签、支撑点、原点、层数、验证阈值与遮挡框都要重定。缺少几何依据时标为近似或停止该部件自动定位。

The included recipe is specific to one CC source revision. Never bypass the input check. Rebuild the part map, pose evidence, label order, support patches, verification targets and privacy mask when onboarding another design. Run a real slice where possible and report any remaining limitations. Never push private assets or initiate a physical print by default.

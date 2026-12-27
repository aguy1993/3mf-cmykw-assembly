# 本地输入 / Local inputs

按下表放置文件。原模型文件可改名，其内容必须与配置匹配。模板文件按名称识别。
Use locally authorized copies. You may rename the source model. Keep the six template filenames unchanged.

| 位置 / Path | 用途 / Purpose |
|---|---|
| `inputs/model.3mf` | CC 的 8 盘拆件工程 / CC split design |
| `inputs/templates/B-PLA-Palette-Mix30-P3C-V5.2.3mf` | P3C 0.4 mm、五色 PLA Palette、子层混色 / Base machine and material profiles |
| `inputs/templates/MYW_CMYKW_demo.3mf` | 肤色、粉橘 / Peach and blush |
| `inputs/templates/CMY_CMYKW_demo.3mf` | 金橙、珊瑚红 / Amber and red |
| `inputs/templates/MYK_CMYKW_demo.3mf` | 棕色 / Brown |
| `inputs/templates/CWK__CMYKW_demo.3mf` | 浅灰，文件名含两个连续下划线 / Gray, note the double underscore |
| `inputs/templates/蜂鸟_挖空减塔加强支撑2.3mf` | 24 色参考工程，第 6 项 PETG Basic / PETG and tower settings |

只做试色条需要六份模板，无需原拆件。模板含机器和耗材参数，请只使用可信来源，先检查打印机启动、换料和结束代码。

The swatch requires the six templates but no figurine. Templates carry machine and filament settings. Use trusted files and review start, change and end G-code before printing.

原版样例 SHA-256 / Reference input SHA-256

```text
51ae78023629b7be522cfbd873f71626dd6a1ceccbe6cdfdf13c2c0394318f90
```

`inspect` 直接统计主文件的 build 节点和外部组件引用。示例读到 8 盘、35 个顶层 build 项、35 个外部模型文件、39 个实例。实例 ID 以组件引用为准，同一文件可包含多个对象。若文件不匹配，先对比模型和版本，切勿只替换哈希。

The original input contains 8 plates, 35 build items, 35 external model files and 39 instances. An external file can contain several objects. A mismatch requires rechecking the geometry and component mapping before any new profile can be used.

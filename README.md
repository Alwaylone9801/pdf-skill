# PDF Skill

一个面向常驻 Agent 的 PDF Skill。它把常见操作放在轻量入口中，把复杂流程、可执行示例和固定脚本按任务分开加载。

## 能做什么

- 阅读、搜索、摘要和定位 PDF 内容
- 提取文字、坐标、表格、内嵌图片和元数据
- 合并、拆分、重排、旋转、裁剪和添加水印
- 创建报告、长表、中文 PDF 和实验记录
- 处理交互式表单和没有字段的静态表格
- 对扫描页执行 OCR，生成可搜索副本
- 压缩、线性化、修复和批量检查 PDF
- 使用 JavaScript、`pdf-lib` 和 `pdfjs-dist`
- 渲染页面并进行排版和交付验收

## 目录

```text
pdf/                    # 实际部署的 Skill
├── SKILL.md            # 入口、任务分流和成本控制
├── references/         # 按任务读取的专题指南
├── examples/           # 可直接运行或复制修改的示例
├── scripts/            # 固定用途的确定性脚本
├── LICENSE.txt
└── NOTICE.txt

tests/                  # 回归测试，部署时不需要
COVERAGE.md             # 能力覆盖和验证记录
```

仓库根目录的 [LICENSE](LICENSE) 和 [NOTICE](NOTICE) 适用于整个项目。`pdf/` 中保留副本，便于单独分发。

Skill 入口只链接到需要的专题。专题再链接到对应的示例。普通任务不需要读取整个目录。

## 部署

1. 在 [GitHub Releases](https://github.com/Alwaylone9801/pdf-skill/releases) 选择版本，从 Assets 下载 `pdf-skill-vX.Y.Z.zip` 和同名的 `.zip.sha256` 文件。GitHub 自动生成的 Source code 压缩包包含整个仓库。
2. 核对校验值后解压，将整个 `pdf/` 文件夹复制到平台的 Skill 目录。确认入口路径为 `pdf/SKILL.md`，保留包内的许可证和归属说明。

也可以直接克隆仓库，复制其中的 [pdf/](pdf/) 目录。两种方式都无需安装仓库的测试依赖。

在下载目录用 PowerShell 校验首版文件。其他版本请替换版本号。

```powershell
$zip = 'pdf-skill-v1.0.0.zip'
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'SHA-256 校验失败，请重新下载'
}
Expand-Archive -LiteralPath $zip -DestinationPath 'pdf-skill-v1.0.0'
```

Linux 用户可运行 `sha256sum -c pdf-skill-v1.0.0.zip.sha256`，macOS 用户可运行 `shasum -a 256 -c pdf-skill-v1.0.0.zip.sha256`。

这个 Skill 没有安装步骤，也没有必须设置的环境变量。平台需要能读取 `SKILL.md`，Agent 需要能从该文件所在目录读取相对路径并执行脚本。

## 基础依赖

环境不确定时，用准备执行任务的 Python 解释器按需检查。以下命令在仓库根目录运行。

```bash
python pdf/scripts/check_environment.py --task tables
python pdf/scripts/check_environment.py --task ocr --lang chi_sim+eng
```

首次配置可用 `--all` 查看所有路线。诊断只检查当前解释器、工具位置、语言数据及可选依赖，不安装软件或修改 PATH。退出成功表示诊断完成，仍需查看各项结果。Python 示例和脚本均可在缺少第三方库时用 `--help` 查看参数。详见[环境排障](pdf/references/troubleshooting.md)。

内置 Python 脚本使用以下包。

```bash
uv pip install pypdf pdfplumber reportlab pypdfium2 Pillow
```

| 依赖 | 用途 |
|---|---|
| `pypdf` | PDF 读写、页面操作和 AcroForm |
| `pdfplumber` | 文本、表格和坐标提取 |
| `reportlab` | PDF 创建和静态页面写入 |
| `pypdfium2` | 页面渲染 |
| `Pillow` | 图片处理和坐标预览 |

只在对应任务需要时安装额外依赖。

| 任务 | 额外依赖 |
|---|---|
| AES 密码保护 | `pypdf[crypto]` |
| Excel 表格导出 | `openpyxl` |
| 压缩、线性化或修复 | `pikepdf`，或系统中的 `qpdf` |
| 本地 OCR | Tesseract 命令行或 `tesserocr`，以及对应语言数据。裁切和 Python 绑定还需要 Pillow |
| 可搜索 PDF | OCRmyPDF，或上述任一 OCR 路线加 `pypdf`、`pypdfium2`、Pillow 和 `pdf.ttf` |
| JavaScript 工作流 | Node.js、`pdf-lib`、`pdfjs-dist` |
| Node 页面渲染 | `@napi-rs/canvas` |

页面渲染也可以使用 Poppler 的 `pdftoppm`。它是替代路径，不是基础脚本的强制依赖。

## 使用示例

下面的命令假设当前目录中存在输入文件，并且 `<skill>` 指向 `pdf/`。

```bash
# 搜索文字并显示带上下文的页码
python "<skill>/examples/extract/find_text.py" input.pdf "order number" --limit 5

# 折行漏检时查找候选，核对原文中的空格与字段边界
python "<skill>/examples/extract/find_text.py" input.pdf "English" --ignore-whitespace

# 合并指定页面并旋转输出页
python "<skill>/examples/operations/assemble.py" merged.pdf \
  --source a.pdf 1,3,4 --source b.pdf all --rotate 1 90

# 已确认续表有 7 个业务列和 48 条数据，排除重复表头和来源页码列
python "<skill>/examples/extract/tables.py" input.pdf tables.xlsx \
  --pages 2 3 --join --strict --expected-columns 7 --expected-rows 48

# 创建中文实验报告。正式数据通过 CSV 传入
python "<skill>/examples/create/chinese_report.py" body.ttf report.pdf \
  --csv measurements.csv

# 查看低置信度词，核对已知编号
python "<skill>/examples/ocr/recognize.py" scan.png text.txt \
  --lang chi_sim+eng --min-confidence 80 --expect "INV-2026-0426"

# 给指定扫描页添加文字层
python "<skill>/examples/ocr/searchable.py" input.pdf searchable.pdf \
  --pages 3 4 --lang eng --expect "3=8135"
```

表格导出会报告各页列数、数据行数、空行和稀疏行。行列数未知时省略相应约束，先检查表头、跨页断行和关键值。无框表格使用 `--borderless`，它默认跳过全空数据行。如需保留空行，添加 `--keep-empty-rows`。仅有横线或行底色的表格可分别指定横纵策略。详见[提取指南](pdf/references/extract.md)。

复杂任务可以复制对应示例到工作目录再修改。示例中的演示数据不能直接用于正式交付。

## OCR 的能力边界

本 Skill 调用本地 OCR 引擎提取文字、生成可搜索副本，方便定位和复核原文。**识别结果是草稿**。中英混排、手写内容和模糊扫描可能出现错字、漏字或串行。即使页面外观完全一致，隐藏文字层里的姓名、编号、金额、单位和表格行列关系仍需对照原图核实。

- `--min-confidence` 帮助定位可疑词。高置信度也可能误识。
- `--expect` 只检查已独立确认的字面片段，未命中时停止写入。中文文字层可能插入空格，例如“实验 记录”会使“实验记录”匹配失败。可用 `find_text.py --ignore-whitespace` 查找候选，再核对原图。
- 排查时，固定图片、引擎版本、语言数据、分辨率和版面模式做对照。若脚本丢失参数、漏处理选定页面或改变原图外观，请作为程序问题排查。若引擎直接识别也有相同误读，可只裁切疑难区域重试，并标明仍无法确认的内容。

两个 OCR 示例都支持 `--backend auto|tesseract|tesserocr`。默认模式下用 `--tesseract` 指定可执行文件路径即可选择命令行。详见 [OCR 指南](pdf/references/ocr.md)。

`convert_pdf_to_images.py` 会把渲染分辨率写入 PNG。`recognize.py` 识别整图或裁切区域时沿用图像分辨率。旧图缺失或误标分辨率时，可按已知值传入 `--dpi`，例如对按 300 DPI 渲染的图片使用 `--dpi 300`。此选项不改变像素。分辨率未知时省略该参数。

## 表格样式

Agent 优先遵循用户指定的样式、模板和投稿要求。没有指定时按用途选用下列样式。直接运行 [CSV 长表](pdf/examples/create/multipage_table.py) 或 [中文实验报告](pdf/examples/create/chinese_report.py) 时，省略 `--style` 即使用 `screen`。

| 样式 | 适用场景 | 设计 |
| --- | --- | --- |
| `screen` | 屏幕阅读、通用报告、用途未说明 | 深蓝灰表头配白字，白色与浅灰蓝隔行交替，细线分隔单元格 |
| `print` | 打印、复印、手写记录 | 灰色表头，白底灰网格，仅对已确认的计算列加浅灰底 |
| `academic` | 论文、学术投稿 | 黑白三线表，省略竖线和底色，续页重绘表头与三条横线 |

以下命令用默认样式排版中文 CSV。请替换为覆盖所需字符的字体文件。使用自定义字体时，可省略 `--bold-font` 让表头沿用正文字体。

```bash
python "<skill>/examples/create/multipage_table.py" data.csv table.pdf \
  --title "尺寸记录" --font body.ttf --bold-font bold.ttf
```

CSV 长表支持用 `--note` 添加表注。打印时可加 `--style print --computed-columns 4 5` 给第 4、5 列加底色，列号从 1 开始。该参数只标记已有结果，不计算数据。

三线表缺少完整网格，默认提取方式可能无法还原列。需要复用数据时保留源文件，导出后逐列核对。配色、对齐和分页要求见[表格设计规范](pdf/references/table-styles.md)。

## 处理原则

- 已知页码时直接定位。长文档先搜索，再读取命中的上下文。
- 文本层可靠时优先使用文本。只有复杂版面、图表或扫描区域需要视觉检查时才渲染。
- 只修改选定页面时只复核受影响页面。用户要求完整审阅时覆盖全部页面。
- 预计需要大量 OCR、视觉阅读或重复渲染时，先说明范围和成本，再决定是否展开。
- 默认保护输入文件。示例和脚本会使用新的输出路径，并在适用时拒绝覆盖。

## 测试

在仓库根目录准备虚拟环境后运行。

```bash
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -r tests/requirements.txt
.venv/Scripts/python.exe -m unittest discover -s tests -v
node tests/test_javascript.mjs
```

可选测试会在相应依赖或字体缺失时跳过。完整覆盖范围和验证边界记录在 [COVERAGE.md](COVERAGE.md)。

## 发布版本（维护者）

完成回归测试并将要发布的提交推送到 `main` 后，为该提交创建带注释的稳定版标签。以下以未来的补丁版本为例。标签注释会成为 Release Notes。

```bash
git tag -a v1.0.1 -m "在这里填写本次变更和升级说明"
git push origin refs/tags/v1.0.1
```

[发布工作流](.github/workflows/release.yml) 仅在创建 `v主版本.次版本.补丁版本` 格式的标签时运行。它从标签对应的提交打包 `pdf/`，解压后运行 [部署检查](tests/test_package.py)，核对入口、链接、许可证、上游版本和修改声明。检查通过后生成 SHA-256 校验文件并上传两个附件。普通分支推送不会发布版本。

## 许可证和来源

本项目的代码、文档、示例和测试统一采用 [Apache License 2.0](LICENSE)（`Apache-2.0`）。单独分发 Skill 时，请保留 [pdf/LICENSE.txt](pdf/LICENSE.txt) 和 [pdf/NOTICE.txt](pdf/NOTICE.txt)。修改上游文件后再分发时，请在相应文件中显著注明改动，并保留适用的归属声明。

本项目基于以下两个固定版本的 PDF Skill 改编。修改范围见 [NOTICE](NOTICE)。

- [Anthropic PDF Skill @ `719bc4d`](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070/skills/pdf) · [许可证](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/pdf/LICENSE.txt)
- [OpenAI PDF Skill @ `49f948f`](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/pdf) · [许可证](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/pdf/LICENSE.txt)

外部依赖、字体和 OCR 语言数据不随本项目分发，各自适用其原有许可证。

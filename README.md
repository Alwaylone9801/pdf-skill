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

把 `pdf/` 目录复制到目标平台的 Skill 目录，并保留其相对目录结构。部署时只需要 `pdf/`，不需要复制本地来源快照、`tests/` 或 `.venv/`。

这个 Skill 没有安装步骤，也没有必须设置的环境变量。平台需要能读取 `SKILL.md`，Agent 需要能从该文件所在目录读取相对路径并执行脚本。

## 基础依赖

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
| 本地 OCR | `tesserocr` 或 `pytesseract`、Tesseract 和语言数据 |
| 可搜索 PDF | OCRmyPDF，或 `examples/ocr/searchable.py` 所需的 `tesserocr` |
| JavaScript 工作流 | Node.js、`pdf-lib`、`pdfjs-dist` |
| Node 页面渲染 | `@napi-rs/canvas` |

页面渲染也可以使用 Poppler 的 `pdftoppm`。它是替代路径，不是基础脚本的强制依赖。

## 使用示例

下面的命令假设当前目录中存在输入文件，并且 `<skill>` 指向 `pdf/`。

```bash
# 搜索文字并显示带上下文的页码
python "<skill>/examples/extract/find_text.py" input.pdf "order number" --limit 5

# 合并指定页面并旋转输出页
python "<skill>/examples/operations/assemble.py" merged.pdf \
  --source a.pdf 1,3,4 --source b.pdf all --rotate 1 90

# 从跨页续表导出 Excel
python "<skill>/examples/extract/tables.py" input.pdf tables.xlsx \
  --pages 2 3 --join

# 创建中文实验报告。正式数据通过 CSV 传入
python "<skill>/examples/create/chinese_report.py" body.ttf report.pdf \
  --csv measurements.csv

# 将指定扫描页添加文字层
python "<skill>/examples/ocr/searchable.py" input.pdf searchable.pdf \
  --pages 3 4 --lang eng --tessdata path/to/tessdata
```

复杂任务可以复制对应示例到工作目录再修改。示例中的演示数据不能直接用于正式交付。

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

## 许可证和来源

本项目的代码、文档、示例和测试统一采用 [Apache License 2.0](LICENSE)（`Apache-2.0`）。单独分发 Skill 时，请保留 [pdf/LICENSE.txt](pdf/LICENSE.txt) 和 [pdf/NOTICE.txt](pdf/NOTICE.txt)。修改上游文件后再分发时，请在相应文件中显著注明改动，并保留适用的归属声明。

本项目基于以下两个固定版本的 PDF Skill 改编。修改范围见 [NOTICE](NOTICE)。

- [Anthropic PDF Skill @ `719bc4d`](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070/skills/pdf) · [许可证](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/pdf/LICENSE.txt)
- [OpenAI PDF Skill @ `49f948f`](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/pdf) · [许可证](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/pdf/LICENSE.txt)

外部依赖、字体和 OCR 语言数据不随本项目分发，各自适用其原有许可证。

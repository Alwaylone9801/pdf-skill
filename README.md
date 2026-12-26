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

docs/                   # 面向使用者和开发者的设计说明、样式预览和排障文档
tests/                  # 回归测试，部署时不需要
COVERAGE.md             # 能力覆盖和验证记录
```

仓库根目录的 [LICENSE](LICENSE) 和 [NOTICE](NOTICE) 适用于整个项目。`pdf/` 中保留副本，便于单独分发。

部署包只包含 `pdf/`。[设计说明](docs/design.md)和[环境检查与排障](docs/environment.md)留在仓库中，供使用者和开发者查阅。

## 部署

1. 在 [GitHub Releases](https://github.com/Alwaylone9801/pdf-skill/releases) 选择版本，从 Assets 下载 `pdf-skill-vX.Y.Z.zip` 和同名的 `.zip.sha256` 文件。GitHub 自动生成的 Source code 压缩包包含整个仓库。
2. 核对校验值后解压，将整个 `pdf/` 文件夹复制到平台的 Skill 目录。确认入口路径为 `pdf/SKILL.md`，保留包内的许可证和归属说明。

也可以直接克隆仓库，复制其中的 `pdf/` 目录。两种方式都无需安装仓库的测试依赖。

在下载目录中运行以下命令。将版本变量设为下载的标签名，保留开头的 `v`。

**PowerShell 校验并解压**

```powershell
$version = 'v1.1.1'
$zip = "pdf-skill-$version.zip"
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'SHA-256 校验失败，请重新下载'
}
Expand-Archive -LiteralPath $zip -DestinationPath "pdf-skill-$version"
```

**Linux 或 macOS 校验**

```bash
version='v1.1.1'
if [ "$(uname -s)" = Darwin ]; then
    shasum -a 256 -c "pdf-skill-$version.zip.sha256"
else
    sha256sum -c "pdf-skill-$version.zip.sha256"
fi
```

这个 Skill 没有安装步骤，也没有必须设置的环境变量。平台需要能读取 `SKILL.md`，Agent 需要能从该文件所在目录读取相对路径并执行脚本。

## 基础依赖

环境不确定时，用准备执行任务的 Python 解释器按需检查。以下命令在仓库根目录运行。

```bash
python pdf/scripts/check_environment.py --task tables
python pdf/scripts/check_environment.py --task ocr --lang chi_sim+eng
```

首次配置可用 `--all` 检查所有任务。诊断只检查当前解释器、工具位置、语言数据及可选依赖，不安装软件或修改 PATH。部分工具可以互相替代，出现 `missing` 时可参考[诊断结果解读](docs/environment.md#看懂诊断结果)，判断缺项是否影响当前任务。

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

## 核心设计

项目将 PDF 处理和结果验收放在同一个 Skill 中。为了让新增功能尽量少影响日常任务，项目分别控制[上下文占用、环境依赖和执行成本](docs/design.md#常驻的成本)。

| 设计选择 | 设计理由 |
| --- | --- |
| 按需加载 | 入口保留常用操作、任务索引和通用约定。表单、OCR、排版等专题独立维护，新增能力时无需把全部细节带入每次对话。 |
| 按任务引入依赖 | 拆分文件、导出 Excel 和识别扫描件需要不同的工具。分开管理依赖，能复用 Agent 已有的环境，也让缺少某个可选工具时其他功能仍然可用。 |
| 脚本与示例分工 | 坐标换算、表单写入等容易出错的重复操作由经过测试的脚本完成。报告和表格则提供可独立运行、便于修改的示例，让 Agent 能适应不同的数据和版式。 |
| 按交付目标验证 | 数据正确和页面显示正确需要分别验证。表格导出关注行列和关键值，表单同时关注字段值与显示效果，正式排版则以最终页面为准。 |
| 控制高成本操作 | 文本检索、页面渲染和整页识别的成本不同。优先利用已有文本和页码线索可以减少重复处理。大规模 OCR 或逐页视觉检查涉及明显的成本取舍，审阅范围由用户决定。 |

### OCR 的能力边界

**OCR 的目标是让扫描件可检索、可回查。** 项目复用本地 Tesseract，重点解决分辨率丢失、识别语言不合适等流程问题，并支持对疑难区域单独重试。

要进一步提高对手写材料、模糊扫描件和复杂表格的识别率，往往需要更大的模型、专门的版面分析工具或多轮推理。为了控制安装体积、维护成本和运行时的资源消耗，通用 Skill 将这类需求留给专用 OCR 工具。

**识别结果仍是草稿。** 姓名、编号、金额、单位和表格行列关系需要对照原图核实。详见[分辨率对照测试与识别误差分析](docs/design.md#扫描件识别)。

### 表格样式

CSV 长表和中文实验报告支持三种样式。用户指定的模板和投稿要求优先，未指定用途时默认采用 `screen`。

| 样式 | 适用场景 | 设计 |
| --- | --- | --- |
| `screen` | 屏幕阅读、通用报告、用途未说明 | 深蓝灰表头配白字，白色与浅灰蓝隔行交替，细线分隔单元格 |
| `print` | 打印、复印、手写记录 | 灰色表头，白底灰网格，仅对已确认的计算列加浅灰底 |
| `academic` | 论文、学术投稿 | 黑白三线表，省略竖线和底色，续页重绘表头与三条横线 |

三线表缺少完整网格，从 PDF 还原列结构时容易出现偏差。需要复用数据时，建议保留源文件。[查看同一份数据的三种排版效果](docs/design.md#表格样式)。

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

完成回归测试并将要发布的提交推送到 `main` 后，为该提交创建带注释的稳定版标签。将下面的 `X.Y.Z` 换成实际版本号。标签注释会成为 Release Notes。

```bash
git tag -a vX.Y.Z -m "在这里填写本次变更和升级说明"
git push origin refs/tags/vX.Y.Z
```

[发布工作流](.github/workflows/release.yml) 仅在创建 `v主版本.次版本.补丁版本` 格式的标签时运行。它从标签对应的提交打包 `pdf/`，解压后运行 [部署检查](tests/test_package.py)，核对入口、链接、许可证、上游版本和修改声明。检查通过后生成 SHA-256 校验文件并上传两个附件。普通分支推送不会发布版本。

## 许可证和来源

本项目的代码、文档、示例和测试统一采用 [Apache License 2.0](LICENSE)（`Apache-2.0`）。单独分发 Skill 时，请保留 `pdf/LICENSE.txt` 和 `pdf/NOTICE.txt`。修改上游文件后再分发时，请在相应文件中显著注明改动，并保留适用的归属声明。

本项目基于以下两个固定版本的 PDF Skill 改编。修改范围见 [NOTICE](NOTICE)。

- [Anthropic PDF Skill @ `719bc4d`](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070/skills/pdf) · [许可证](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/pdf/LICENSE.txt)
- [OpenAI PDF Skill @ `49f948f`](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/pdf) · [许可证](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/pdf/LICENSE.txt)

外部依赖、字体和 OCR 语言数据不随本项目分发，各自适用其原有许可证。

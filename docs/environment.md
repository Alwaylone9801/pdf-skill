# 环境检查与排障

[项目首页](../README.md) · [设计说明](design.md)

Skill 部署包只包含指令、示例和脚本。执行这些脚本的 Python、字体和外部工具由运行 Agent 的环境提供。判断环境是否够用，首先要知道这次希望得到什么文件。

## 从任务判断缺少什么

| 目标 | 一种可行的配置 | 容易混淆的地方 |
| --- | --- | --- |
| 拆分、合并或重排 PDF | `pypdf` | 页面操作通常无需安装 OCR 引擎。 |
| 把文字型 PDF 中的表格导出为 Excel | `pdfplumber`、`openpyxl` | 前者提取表格，后者写入工作簿。扫描表格还涉及文字识别和行列还原。 |
| 生成并检查中文报告 | `reportlab`、覆盖所用字符的字体，以及 `pypdfium2` 和 `Pillow` | 生成和渲染可以分别配置。已有 Poppler 时也可以用 `pdftoppm` 检查页面。 |
| 识别一张已有的图片 | Tesseract 命令行和所需语言数据 | 整图识别无需 Python 绑定。裁切图片还需要 Pillow。 |
| 给 PDF 中的扫描页添加文字层 | 在上述命令行配置上加 `pypdf`、`pypdfium2`、`Pillow` 和 `pdf.ttf` | 这是项目内选页处理脚本的配置。使用 OCRmyPDF 时由它自己的运行环境决定依赖。 |

## 看懂诊断结果

从包含 `pdf/` 的目录运行以下命令。如果平台为 Agent 配置了专用 Python，请将 `python` 换成该解释器的路径。诊断只报告当前环境，既不会安装包，也不会修改 PATH。

```bash
python pdf/scripts/check_environment.py --task tables
python pdf/scripts/check_environment.py --task ocr --lang chi_sim+eng
```

**先看第一行的 Python 路径。** 终端和 Agent 可能使用不同的虚拟环境。如果路径不同，即使终端能正常导出 Excel，Agent 仍有可能找不到同一个包。

下面是一份表格检查结果的节选。

```text
[tables]
  pdfplumber  found
  openpyxl  missing
```

这个环境可以尝试提取表格，但还缺少写入 Excel 的包。若目标确实是 Excel，可以在同一环境中安装 `openpyxl`。诊断成功只表示检查已完成。实际导出一份小表并重新打开，才能验证整条流程。

OCR 检查可能同时列出多个可替代的工具。先看与目标对应的结果行，再判断是否需要安装软件。

| 诊断结果 | 如何理解 |
| --- | --- |
| `tesserocr  missing`，但 `Image text` 列出 `Tesseract CLI` | 有可用的命令行识别方式，通常可以跳过 Python 绑定。 |
| `CLI languages missing  chi_sim` | 引擎能运行，但当前语言目录未列出简体中文。检查语言包和实际使用的目录。 |
| `Image text` 可用，`Selected-page PDF` 提示还缺依赖 | 图片识别和 PDF 文字层生成有不同要求。只需要纯文本时，后者的缺项不影响本次任务。 |
| `check --tessdata and pdf.ttf` | 检查语言数据目录是否正确，以及其中是否包含文字层所需的 `pdf.ttf`。 |

## 环境看起来正常，结果仍有问题

- **终端能找到 Tesseract，Agent 找不到。** 已启动的进程可能还在使用旧的 PATH。重启会话或在诊断时用 `--tesseract` 指定可执行文件的完整路径，可以判断问题是否出在路径上。
- **中文报告能打开，却出现方框或缺字。** 检查实际使用的正文和粗体字体是否都包含缺失字符，尤其是单位、上下标和生僻字。
- **扫描件能搜到编号，姓名却不对。** 这类问题需要区分输入分辨率、识别语言和引擎本身的误差。具体对照见[扫描件识别](design.md#扫描件识别)。

反馈问题时，一份可复现的脱敏样件、期望结果、实际结果和相关诊断片段通常就够了。分享前请移除日志里的个人路径和原文内容。

# PDF Skill

PDF Skill 为 AI Agent 提供日常处理 PDF 的能力，适合长期启用。你可以请它查原文、合并文件、提取图表或填写表单，也可以把一组实验数据交给它，生成中文报告并逐页检查排版。

[下载安装包](https://github.com/Alwaylone9801/pdf-skill/releases) · [安装说明](#安装) · [测试与维护记录](COVERAGE.md)

## 为什么把文件处理和版面检查放在一起

填一张申请表时，姓名可能已经完整写进了 PDF，打印出来却少了最后一个字。反过来，把名字直接画在横线上，打印效果很好，收件人却没法在表单框里修改它。

这就是本项目合并两套 PDF Skill 的原因。把 Anthropic 的文档处理示例和表单工具与 OpenAI 的版面检查方法结合起来，Agent 就能同时核对**文件里保存的内容**和**读者看到的页面**。你只需说明用途，比如“这份表还要交给同事继续填”，就能帮它判断哪些字段需要保留编辑能力。

## 为什么适合常驻

你可能经常处理 PDF，却很少需要一次用上全部功能。拿一份上百页的实验报告来说，下面三件事需要花的工夫就很不一样。

| 你可以这样问 | 值得花时间的地方 |
| --- | --- |
| “试验温度是多少？给我原文和页码。” | 先搜索并读上下文，确认数字对应的实验条件。文字清楚时，没必要逐页看图。 |
| “把附录里的测量表导成 Excel，我还要拿它算平均值。” | 重点核对跨页处有没有少一行、多一行，单位和编号有没有变。保留来源页码，方便回查。 |
| “明天要交印，请逐页检查有没有文字溢出、表格被截断。” | 这时每一页的实际外观都重要。只读文字或抽查几页，回答不了这个问题。 |

常用操作集中在一份简短的[入口说明](pdf/SKILL.md)里。查一个数字时，Agent 可以把更多上下文留给报告原文。遇到跨页表格时，再从[提取指南](pdf/references/extract.md)里找现成的例子，省去从头写脚本的工夫。

给几百页扫描件做文字识别（OCR）可能很耗时。遇到这类任务，Skill 会提醒 Agent 先说明工作量和可选做法。你要求逐页检查时，改成抽查需要先征得你的同意。

## 哪些结果值得再核对

### 一张 48 条记录的表，为什么导出了 154 行？

我们在一次[跨页表格测试](COVERAGE.md)中尝试按文字位置划分行列，结果把单元格里的换行也算成了新记录。Excel 能正常打开，48 条记录却变成了 154 行。改用原表的横线来区分记录后，数据恢复到了 48 行、7 列。

如果你知道原表有多少条记录，可以把这个数告诉 Agent，方便它在导出前发现异常。即使数量吻合，仍要核对关键值和跨页处的记录。

制作报告时也有类似的取舍。[三种表格样式](pdf/references/table-styles.md)分别照顾屏幕阅读、纸质记录和论文投稿。默认的屏幕样式用浅色隔行，方便沿着一行读到最右边。投稿常用的三线表去掉了竖线，日后从 PDF 还原列会更难。还要继续计算的话，最好把源数据和报告一起保存。

### 扫描件已经能搜索了，为什么还要保留原图？

给扫描页加上可搜索的文字层后，页面看起来可以和原图完全一样，复制出来的姓名却可能是错的。在一张中英混排的测试单上，整页识别读对了单号，却读错了姓名。单独截出那一行，改用中文识别后才读对。

**OCR 适合帮你找到原文。** 用到姓名、编号、金额、单位和表格里的对应关系时，仍需对照原图。搜不到也不能断定原文没有写。文字层里多出的一个空格，就可能让“实验记录”变成“实验 记录”。[了解 OCR 的能力边界](pdf/references/ocr.md)

## 安装

适用于能读取 `SKILL.md`、按相对路径打开配套文件并执行本地脚本的 Agent 平台。

1. 从 [GitHub Releases](https://github.com/Alwaylone9801/pdf-skill/releases) 的 Assets 下载 `pdf-skill-vX.Y.Z.zip` 和对应的 `.zip.sha256` 校验文件。
2. 核对 SHA-256 后解压，把整个 `pdf/` 文件夹放进平台的 Skills 目录。若已克隆仓库，直接复制 [pdf/](pdf/) 即可。
3. 确认入口路径是 `pdf/SKILL.md`。找一份熟悉的 PDF 试试，例如“请找出这份报告的结论，附上原文和页码”。

<details>
<summary>如何核对下载的文件？</summary>

在下载目录打开终端，把下面的 `X.Y.Z` 换成下载的版本号。Windows 用户可在 PowerShell 里运行以下命令，将输出与校验文件中的 SHA-256 值比较。

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath 'pdf-skill-vX.Y.Z.zip'
```

Linux 可用 `sha256sum -c pdf-skill-vX.Y.Z.zip.sha256`，macOS 可用 `shasum -a 256 -c pdf-skill-vX.Y.Z.zip.sha256`。校验值不一致时请重新下载。

</details>

**依赖按用途安装。** 如果你只想拆分、合并文件，Python 环境里有 `pypdf` 就能开始。导出 Excel 会用到 `pdfplumber` 和 `openpyxl`。识别扫描件需要 OCR 引擎和相应的语言数据。也可以直接请 Agent “检查当前环境能否提取中文扫描件，先别安装软件”。详见[依赖与排障指南](pdf/references/troubleshooting.md)。

## 反馈与维护

遇到表格错列、页面遗漏或排版异常时，最有帮助的是一份能复现问题的脱敏样件，以及你期望和实际得到的结果。涉及 OCR 时，请尽量附上脱敏后的图片、识别语言和已知的扫描分辨率，方便判断误差来自哪一步。

[能力覆盖与验证记录](COVERAGE.md)列出了已测试的场景、尚未验证的边界，以及本地复测和发布方法。

## 许可证和来源

本项目的代码、文档、示例和测试统一采用 [Apache License 2.0](LICENSE)（`Apache-2.0`）。单独分发 Skill 时，请保留 [pdf/LICENSE.txt](pdf/LICENSE.txt) 和 [pdf/NOTICE.txt](pdf/NOTICE.txt)。修改上游文件后再分发时，请在相应文件中显著注明改动，并保留适用的归属声明。

本项目基于以下两个固定版本的 PDF Skill 改编。修改范围见 [NOTICE](NOTICE)。

- [Anthropic PDF Skill @ `719bc4d`](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070/skills/pdf) · [许可证](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/pdf/LICENSE.txt)
- [OpenAI PDF Skill @ `49f948f`](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/pdf) · [许可证](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/pdf/LICENSE.txt)

外部依赖、字体和 OCR 语言数据不随本项目分发，各自适用其原有许可证。

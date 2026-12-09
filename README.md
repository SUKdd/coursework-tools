# coursework-tools

课程作业流水线：试卷 OCR 与公式还原、题库解析、实验报告套模板、手写版作业合成。

| 项目 | 说明 | 版本 | 分支 |
|---|---|---|---|
| [试卷 OCR 与公式还原](projects/exam-ocr) | 字体子集反查、字形码表 dump、单元格切分，用于还原扫描件里的公式与符号 | `v1` | — |
| [作业四 · 字体与公式解码](projects/hw4-decode) | 分析试题 PDF 内嵌字体、GSUB 表与字形映射，输出可读文本 | `v1` | — |
| [测验题库图片解析](projects/quiz22) | 题目图片批量切分、多倍放大、ASCII 渲染与 OCR 结果汇总 | `v1` | — |
| [字形匹配工具](projects/glyph-match) | 按字形轮廓与组件比对，把扫描字符映射回 Unicode | `v1` | — |
| [电磁场试卷答案整理](projects/em-field-exam) | 试卷逐题切图、答案排版、公式渲染 | `v1` | — |
| [电磁场作业留档](projects/em-field-hw) | 作业原始 HTML、截图与结构化扫描结果 | `v1` | — |
| [通信原理实验报告](projects/comm-principle-lab) | 六个实验（基带/HDB3/PAM/PCM/2ASK/2DPSK）报告生成，图片映射与模板套用 | `v1` | — |
| [通信原理课件处理](projects/comm-principle-ppt) | PPT 文本抽取与批量复制脚本 | `v1` | — |
| [实验报告模板套用](projects/lab-report-template) | 按学校模板填充姓名学号与实验内容，输出 docx | `v1` | — |
| [复变函数作业 · 手写版合成](projects/complex-analysis-hw) | 手写笔迹渲染与分册 PDF 合成 | `v1` | — |

文本文件 400 个，图片 566 张。

> 密钥、Cookie 与会话令牌在入库前已剔除或替换为 `<REDACTED>`。

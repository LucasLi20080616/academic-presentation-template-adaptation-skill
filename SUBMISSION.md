# 学术 PPT 模板与格式适配 Skill 提交说明

## 好任务

科研人员做学术汇报时，模板套用与格式适配是最耗时的机械劳动，也是最容易「看起来像但用不了」的环节。现有 AI 工具的失败很集中：论文原文被整段粘进默认模板，母版与版式并未真正继承；文本框溢出后靠把字号压到不可读来硬塞；图表图片被拉伸变形、图号与正文引用错位；只把封面和前三页修好、其余页面仍是旧模板；导出 PDF 后字体被替换、图片丢失、备注错位。结果「像一份 PPT」，却无法进入真实科研流程。

本题把这个真实问题做成一个可复用的 Skill：把论文内容**真正套用进给定的可编辑模板**（母版/版式/占位符），而不是从空白版式重建。它识别模板结构、把内容写入正确版式并保留主题字体/主题色、处理溢出与字体回退、等比适配图表、整册统一页脚/页码/留白/字号，并导出 PDF/PNG 逐页核对。它**不负责**论文精读综述、数据可视化算法本身、学术润色与 PPT 软件开发。

值得做，是因为它把「真套模板 + 版式不塌 + 图表不歪 + 整册一致 + 导出可复跑」作为硬约束，直击学术演示里最耗时、最需要一致性、也最难复核的环节。

## 好作品

Skill 由入口 `SKILL.md` 与 `resources/` 组成，分工如下：

- **SKILL.md**：用途、适用条件、调用方式、输入输出、8 条红线、S0–S8 完整流程、异常处理表、自检清单、最小调用示例。
- **resources/template_inspect.py**：识别模板的母版、版式、占位符（idx/type/位置/尺寸）、主题字体与主题色，输出 `template_report.json`。
- **resources/adapt_deck.py**：用模板的版式（非空白版式）逐页 `add_slide`，把标题/主张/要点写入对应占位符（继承主题字体色），图片等比缩放放入容器，占位符缺失时记录 issue。
- **resources/render_deck.py**：`.pptx` → PDF + 逐页 PNG（office-renderer → libreoffice → PyMuPDF 三级回退），并校验 PDF 页数、每页文字是否可提取（字体未丢）。
- **resources/placeholder_mapping.json**：页型→版式、字段→占位符的映射配置。
- **resources/layout_rules.md / font_rules.md / figure_rules.md / consistency_rules.md**：版式约束（字号阶梯/溢出处理/对齐）、字体颜色（中英搭配/对比度/回退）、图表适配（重绘/引用原图/矢量、等比缩放）、批量一致性（整册统一+校验）规则。
- **resources/outline.schema.json / outline.template.json / evidence_map.schema.json / example.md**：页级大纲、证据映射的结构约定与最小调用示例。

主要步骤：S0 读输入与模板 → S1 识别模板结构 → S2 主线与页级大纲 → S3 图表适配决策 → S4 证据映射 → S5 套模板填内容 → S6 渲染与批量一致性校验 → S7 版本记录与逐页核对 → S8 result.json 自检交付。核心判断规则是「每页落在模板版式上、母版继承可查、版式不溢出不硬缩、图表不歪、整册一致、导出可复跑」。

复用到新案例：替换论文 PDF 与模板 `.pptx`，先跑 `template_inspect.py` 更新 `placeholder_mapping.json`，再按流程重写 `outline.json`/`evidence_map.json`，脚本不变。

## 好效果

本地已验证脚本可运行：`template_inspect.py`、`adapt_deck.py`、`render_deck.py` 均通过 `python -m py_compile` 语法校验；所有 JSON 资源合法；全部提交文件为 UTF-8 文本且不含凭证；`template_inspect.py` 能正确读出 python-pptx 模板的母版/版式/占位符结构，`adapt_deck.py` 能按版式写入占位符并继承主题样式。

尚未在正式案例上跑出分数（正式测试案例、模板、白板与测评结果由平台生成，参赛者不提前提交）。已知限制：主题字体/主题色通过解析 `theme1.xml` 提取，个别自定义主题的字段可能不全；渲染依赖 `office-renderer` 或 `libreoffice`，两者都缺时 PNG 预览可能为空（脚本会如实标注 `partial`）；字体回退需要 `font-discovery` 配合；位图无数据时只能引用原图。以上为实际做过的验证与诚实限制，未编造基准分数。

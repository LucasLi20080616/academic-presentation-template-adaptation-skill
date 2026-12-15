---
name: academic-deck-template-adapt
description: "把论文内容真正套用进给定的可编辑 PPT 模板（母版/版式/占位符），而非从空白版式重建。识别模板的母版、版式、占位符、主题字体与主题色，把页级主张与图表写入正确版式并保留主题样式，处理文本框溢出、标题过长、字体缺失回退、图表等比缩放与矢量位图混排，整册统一页脚/页码/标题/留白/字号层级，导出 PDF/PNG 预览并逐页核对，输出含 case_id 与全部 output_contract 字段的 result.json。不负责论文精读综述、数据可视化算法与学术润色。"
---

# 学术 PPT 模板与格式适配 Skill

## 何时使用

当需要把一篇论文/研究材料**套进给定的可编辑 PPT 模板**，交付一份「真实继承母版/版式/占位符」的学术汇报时使用。输入是论文 + 一个实际模板（`.pptx`，含母版与版式）+ 可能需要适配的起始 deck + 固定听众/时长/页数约束；输出是可编辑 `.pptx`（继承模板主题）+ PDF/PNG 预览 + 页级证据映射 + 逐页核对记录 + `result.json`。

与前两题「从零生成」不同，本题的核心是**适配已有模板**：内容的文字、版式、字体、颜色都要落进模板既定的母版/版式/占位符，而不是另起一套样式。

**不负责**：论文精读与文献综述、科研绘图的数据可视化算法本身、学术写作润色、PPT 软件本身开发。

## 核心红线（违反即失败）

1. **真套模板，不另起炉灶**：必须用模板的母版/版式/占位符写入内容，继承主题字体与主题色；禁止用空白版式手搓一套「看起来像模板」的样式。
2. **母版继承可查**：封面到结论的每一页都必须落在模板的某一张版式上，版式与占位符的继承关系可被 `template_inspect.py` 复跑验证；禁止只修封面和前三页、其余页仍是旧模板。
3. **版式不溢出、不硬缩**：固定版心内完成定位对齐；文字溢出时先精简内容或换行，**禁止**用自动缩放把字号压到不可读；标题过长换行而非缩小。
4. **字体缺失必回退并记录**：用 `font-discovery` 确认字体可用，缺失时回退到同族/系统字体并在 `version.json` 记录，禁止字体替换导致版式错乱却不声明。
5. **图表适配不拉伸不裁瞎**：按容器**等比缩放或裁切**，保留坐标轴与图例可读性；图号与正文引用严格一致；矢量图与位图混排时分别处理。
6. **数字与编号不改写**：数字、单位、方法名、图注与论文原文逐字一致，禁止取整、禁止凭空生成曲线、禁止把示意图当数据。
7. **批量一致可复跑**：整册页脚/页码/标题位置/留白/字号层级统一，处理后跑校验脚本核对完整性与导出件，能由他人按记录复跑逐页核对。
8. **结果如实**：`result.json` 含 `case_id` + 全部 `output_contract` 字段 + status/sources/uncertainty/change_records，不捏造基准分数、不伪造未做的检查。

## 输入与输出

### 输入（运行时）
- `/input/case.json`：`case_id`、论文路径、模板 `.pptx` 路径（含母版/版式）、起始 deck（若需编辑适配）、听众/时长/页数上限、`output_contract` 字段清单。
- `task.md` + 论文 PDF（`pdf-text-tool` 提取，扫描件用 `ocr-tool`）。

### 输出（写入 `/app/output`）
- `deck.pptx`（继承模板母版/版式/占位符）+ `preview.pdf` + `previews/*.png`
- `template_report.json`（母版/版式/占位符/主题字体色清单）
- `outline.json` + `evidence_map.json`（页级大纲与证据映射）
- `version.json` + `diffs/`（修改与字体回退记录）
- `result.json`（含 `case_id` + `output_contract` 全字段 + 状态/来源/不确定性/修改记录）

## 完整流程 S0–S8

### S0 读输入与模板
读 `/input/case.json`，记录 `case_id`、论文路径、模板路径、`output_contract`、听众/时长/页数上限。用 `pdf-text-tool` 提取论文全文（扫描件用 `ocr-tool`）。PDF 加密则如实记录不猜内容。

### S1 识别模板结构（模板套用）
```
python resources/template_inspect.py --template /input/template.pptx --out /app/output/template_report.json
```
产出模板的母版列表、每张版式的占位符（idx/type/name/位置/尺寸）、主题字体、主题色。据此确定「封面用哪张版式、内容页用哪张、证据页用哪张」。占位符缺失时启用替代方案（见异常处理）。

### S2 主线提取与页级大纲
从论文提取 Hook→Gap→RQ→Method→Results→Conclusion→Limitation→Takeaway，一页一个主张（claim）+ ≤5 条短语化 bullets + figure_refs + 讲解备注。页型与模板版式一一对应（title/section/content/evidence/conclusion）。

### S3 图表适配决策
对每处图表引用决策并写进 `figure_refs`：
- `[重绘] Fig. N`：有数据可复现，重绘后等比缩放放入容器。
- `[原图] Fig. N`：位图无数据，`pdf-render-tool` 裁出原图，保留编号与图注，等比缩放不拉伸。
- `[矢量] Fig. N`：矢量图保持矢量，不栅格化。详见 `resources/figure_rules.md`。

### S4 证据映射
每页建 `evidence_map.json` 记录（slide_id → claim → source{Fig/Table/Eq/section/page} → 原句逐字 → 数字逐字 → ref_consistent）。

### S5 套模板填内容（版式约束 + 字体颜色 + 图表适配）
```
python resources/adapt_deck.py --template /input/template.pptx --outline outline.json --mapping resources/placeholder_mapping.json --out /app/output/deck.pptx
```
脚本**用模板的版式**（不是空白版式）逐页写入：
- title → 标题占位符，claim/bullets → 正文占位符，继承主题字体/主题色。
- 溢出处理：按 `layout_rules.md` 的字号间距阶梯，先换行、再精简 bullets，不缩字号。
- 字体：按 `font_rules.md` 做中英搭配与回退，缺失则记录。
- 图表：按 `figure_rules.md` 等比缩放/裁切放入图片占位符。

### S6 渲染与批量一致性校验
```
python resources/render_deck.py --deck /app/output/deck.pptx --out /app/output
```
导出 PDF + 逐页 PNG，并校验：字体是否被替换、文字是否溢出、图片是否丢失、页脚/页码/标题位置/留白/字号层级是否整册一致。发现偏差逐页记录到 `diffs/`。

### S7 版本记录与逐页核对
每轮修改用 `version.json` 登记（改了什么、为什么改、字体回退），产出逐页 diff。反读 `preview.pdf` 确认文字可复制、页序正确、母版继承可复跑。

### S8 生成 result.json 并自检
读 `output_contract` 逐项填全 + case_id + status/sources/uncertainty/change_records。确认可被 `json.load` 解析、无凭证泄漏、`template_report.json` 与实际 deck 一致。

## 异常处理

| 情况 | 处置 |
|---|---|
| 模板缺某类版式 | 用最接近的版式替代，占位符缺失则在空白处加文本框并记录 change_records，主题字体色保持一致 |
| 模板占位符不足 | 复用现有占位符，不删页脚/配色；记录替代方案 |
| 文本框溢出 | 先换行、再精简 bullets，不缩小字号；仍溢出则标记 uncertainty |
| 标题过长 | 换行到两行，字号不缩 |
| 字体缺失 | `font-discovery` 找可用字体，回退同族/系统字体，记录到 version.json |
| 图表源失效 | 标注「图源失效，无法取图」，保留编号引用，不凭空生成 |
| 矢量图与位图混排 | 矢量图保留矢量，位图按 DPI 检查，等比缩放不拉伸 |
| 导出 PDF 字体替换/图片丢失 | 记录到 diffs，改用可嵌入字体重导 |
| 库缺失 | `pip install python-pptx`；仍失败记录 partial，保留文本成果 |

## 自检清单（交付前逐项打勾）

- [ ] 每页都落在模板的某张版式上，母版/占位符继承可被 template_inspect.py 复跑验证
- [ ] 主题字体/主题色被保留，未另起一套样式
- [ ] 文字无溢出、标题过长已换行、字号未被压到不可读
- [ ] 字体缺失已回退并记录，导出 PDF 未出现字体替换/图片丢失
- [ ] 图表等比缩放/裁切，坐标轴与图例可读，图号与正文引用一致
- [ ] 整册页脚/页码/标题位置/留白/字号层级统一
- [ ] 数字/单位/图注逐字一致，无取整、无凭空生成
- [ ] `.pptx` 可打开可编辑，PDF/PNG 预览已生成，与 pptx 渲染一致
- [ ] `result.json` 含 case_id + 全部 output_contract 字段，可解析
- [ ] 未写入任何凭证/API Key

## 最小调用示例（示意，非正式案例结果）

```bash
# 1. 提取论文文本
pdf-text-tool extract --input paper.pdf --output /app/work/paper.txt
# 2. 识别模板结构
python resources/template_inspect.py --template /input/template.pptx --out /app/output/template_report.json
# 3. 由 AI 按 S2-S4 编写 outline.json 与 evidence_map.json
# 4. 套模板填内容（真正继承母版/版式/占位符）
python resources/adapt_deck.py --template /input/template.pptx --outline outline.json --mapping resources/placeholder_mapping.json --out /app/output/deck.pptx
# 5. 渲染 + 批量一致性校验
python resources/render_deck.py --deck /app/output/deck.pptx --out /app/output
# 6. 写 result.json（按 case.json 的 output_contract 填全字段）
```

以上输入/输出均为示意，正式运行时以 `/input/case.json` 与 `task.md` 为准。

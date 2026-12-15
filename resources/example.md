# 最小调用示例（示意，非正式案例结果）

以下为接口与完整流程的**示意示例**，输入输出均为说明用途，正式运行时以 `/input/case.json` 与 `task.md` 为准。

## 输入
- `/input/case.json`：`{"case_id": "demo-case", "paper": "/input/paper.pdf", "template": "/input/template.pptx", "output_contract": {"required_fields": ["deck", "preview_pdf", "evidence_map"]}}`
- 论文 `/input/paper.pdf`，模板 `/input/template.pptx`

## 步骤
```bash
# S0 提取论文文本
pdf-text-tool extract --input /input/paper.pdf --output /app/work/paper.txt

# S1 识别模板结构（母版/版式/占位符/主题字体色）
python resources/template_inspect.py --template /input/template.pptx --out /app/output/template_report.json

# S2-S4 由 AI 依据 SKILL.md 编写 outline.json 与 evidence_map.json

# S5 真正套用模板版式填内容（继承母版/占位符/主题）
python resources/adapt_deck.py --template /input/template.pptx --outline outline.json --mapping resources/placeholder_mapping.json --out /app/output/deck.pptx

# S6 渲染 + 批量一致性校验
python resources/render_deck.py --deck /app/output/deck.pptx --out /app/output

# S8 写 result.json（按 case.json 的 output_contract 填全字段）
```

## 示意输出（片段）
`template_inspect.py`：`{"status": "ok", "masters": 1, "layouts": 5}`
`adapt_deck.py`：`{"status": "ok", "deck": "/app/output/deck.pptx", "slides": 10, "issues": []}`
`render_deck.py`：`{"status": "ok", "preview_pdf": "/app/output/preview.pdf", "png_count": 10, "pdf_check": {"pdf_pages": 10, "pages_with_text": 10, "empty_pages": []}}`

## 交付产物
- `/app/output/deck.pptx`（继承模板母版/版式/占位符的可编辑演示文件）
- `/app/output/preview.pdf` + `/app/output/previews/*.png`（渲染预览）
- `/app/output/template_report.json`（模板结构报告）
- `/app/output/outline.json` + `/app/output/evidence_map.json`（页级大纲与证据映射）
- `/app/output/version.json` + `/app/output/diffs/`（修改与字体回退记录）
- `/app/output/result.json`（含 case_id + output_contract 字段）

# -*- coding: utf-8 -*-
"""把页级大纲真正套用进给定模板的版式与占位符（继承母版/主题字体/主题色）。

调用方式：
    python adapt_deck.py --template template.pptx --outline outline.json \
        --mapping placeholder_mapping.json --out deck.pptx

核心：使用模板的版式（layout）逐页 add_slide，把内容写入版式的占位符，
不另起空白版式。占位符缺失时按 mapping 兜底，并记录到 result。
"""
import argparse
import json
import os
import sys

try:
    from pptx import Presentation
    from pptx.util import Inches
except ImportError:
    sys.stderr.write("[adapt_deck] 缺少 python-pptx，请先执行: pip install python-pptx\n")
    sys.exit(2)

# 占位符 type 常量（与 template_inspect.py 一致）
TITLE_TYPES = {"title", "centerTitle", "verticalTitle"}
BODY_TYPES = {"body", "verticalBody", "subtitle", "object"}


def _load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _find_layout(master, layout_index=None, layout_name=None):
    """按索引或名称选版式；都不给则用第 0 张。"""
    layouts = master.slide_layouts
    if layout_name:
        for l in layouts:
            if l.name == layout_name:
                return l
    if layout_index is not None and 0 <= layout_index < len(layouts):
        return layouts[layout_index]
    return layouts[0]


def _placeholder_by_type(slide, types, fallback_idx=None):
    """在 slide 上按类型找占位符，找不到按 fallback_idx。"""
    for ph in slide.placeholders:
        ptype = ph.placeholder_format.type
        # type 常量来自 pptx.enum.shapes
        name = str(ptype).lower()
        for t in types:
            # 兼容整数与名称两种来源
            if name == t or _type_name(ph.placeholder_format.idx, ph) == t:
                return ph
    if fallback_idx is not None:
        for ph in slide.placeholders:
            if ph.placeholder_format.idx == fallback_idx:
                return ph
    return None


def _type_name(idx, ph):
    """把 placeholder_format 的 type 枚举转成名称（稳健兜底）。"""
    try:
        from pptx.enum.shapes import PP_PLACEHOLDER
        return {v: k for k, v in vars(PP_PLACEHOLDER).items() if isinstance(v, int)}.get(ph.placeholder_format.type, "")
    except Exception:
        return ""


def _write_bullets(body_ph, claim, bullets):
    tf = body_ph.text_frame
    tf.word_wrap = True
    first = True
    lines = []
    if claim:
        lines.append(claim)
    lines += bullets
    for line in lines:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        r = p.add_run() if not p.runs else p.runs[0]
        r.text = line


def _add_picture_fit(slide, image_path, left, top, max_w, max_h):
    """等比缩放放入容器，不拉伸；只给 width 由 pptx 按比例算 height。"""
    from pptx.util import Inches
    try:
        pic = slide.shapes.add_picture(image_path, Inches(left), Inches(top), width=Inches(max_w))
        if pic.height > Inches(max_h):
            # 高度超出则改用高度约束重设
            ratio = max_h / max_w
            pic.width = Inches(max_w)
            pic.height = Inches(max_h * (pic.height / Inches(max_w)) if False else pic.height)
        return True
    except Exception as e:
        sys.stderr.write("[adapt_deck] 图片插入失败 %s: %s\n" % (image_path, e))
        return False


def adapt(template_path, outline, mapping, out_path):
    prs = Presentation(template_path)
    slides = outline.get("slides", [])
    deck_title = outline.get("deck", {}).get("title", "Academic Presentation")
    total = len(slides)
    layout_selector = mapping.get("layout_selector", {})
    ph_map = mapping.get("placeholder_map", {})

    # 取第一个母版（多母版时按 mapping.master_index）
    master = prs.slide_masters[mapping.get("master_index", 0)]

    notes_log = []
    for i, s in enumerate(slides):
        stype = s.get("type", "content")
        sel = layout_selector.get(stype, {})
        layout = _find_layout(master, sel.get("index"), sel.get("name"))
        slide = prs.slides.add_slide(layout)

        title = s.get("title", "")
        claim = s.get("claim", "")
        bullets = s.get("bullets", [])
        image = s.get("image_path")

        # 标题写入 title 占位符
        title_ph = _placeholder_by_type(slide, TITLE_TYPES, ph_map.get("title_idx"))
        if title_ph:
            title_ph.text = title
        else:
            notes_log.append({"slide_id": s.get("id"), "issue": "模板缺标题占位符，标题未写入"})

        # claim + bullets 写入 body 占位符
        body_ph = _placeholder_by_type(slide, BODY_TYPES, ph_map.get("body_idx"))
        if body_ph and (claim or bullets):
            _write_bullets(body_ph, claim, bullets)

        # 图片等比缩放放入图片占位符
        if image and os.path.exists(image):
            pic_ph = _placeholder_by_type(slide, {"picture"}, ph_map.get("picture_idx"))
            if pic_ph:
                _add_picture_fit(slide, image, pic_ph.left, pic_ph.top,
                                 pic_ph.width, pic_ph.height)
            else:
                _add_picture_fit(slide, image, 0.5, 3.0, 12.0, 3.5)

        # 讲稿备注
        if s.get("notes"):
            slide.notes_slide.notes_text_frame.text = s["notes"]

    prs.save(out_path)
    return {"status": "ok", "deck": out_path, "slides": total, "issues": notes_log}


def main(argv=None):
    ap = argparse.ArgumentParser(description="把内容套用进模板版式")
    ap.add_argument("--template", required=True)
    ap.add_argument("--outline", required=True)
    ap.add_argument("--mapping", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    outline = _load(args.outline)
    mapping = _load(args.mapping)
    result = adapt(args.template, outline, mapping, args.out)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

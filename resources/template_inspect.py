# -*- coding: utf-8 -*-
"""识别 PPT 模板的母版、版式、占位符、主题字体与主题色，输出结构化报告。

调用方式：
    python template_inspect.py --template template.pptx --out template_report.json

依赖：python-pptx。主题字体/主题色从 ppt/theme/theme1.xml 提取（python-pptx 无公开 API）。
"""
import argparse
import json
import re
import sys
import zipfile

try:
    from pptx import Presentation
    from pptx.util import Emu
except ImportError:
    sys.stderr.write("[template_inspect] 缺少 python-pptx，请先执行: pip install python-pptx\n")
    sys.exit(2)

PLACEHOLDER_TYPE = {
    0: "body", 1: "chart", 2: "clipArt", 3: "date", 4: "footer", 5: "header",
    6: "media", 7: "object", 8: "picture", 9: "slideNumber", 10: "subtitle",
    11: "table", 12: "title", 13: "centerTitle", 14: "verticalBody", 15: "verticalTitle",
}


def _emu_to_inch(v):
    try:
        return round(Emu(v).inches, 3)
    except Exception:
        return None


def _theme_fonts_colors(pptx_path):
    """从 theme1.xml 提取主题字体与主题色。"""
    fonts = {}
    colors = []
    try:
        with zipfile.ZipFile(pptx_path) as z:
            theme_name = next((n for n in z.namelist() if n.startswith("ppt/theme/") and n.endswith(".xml")), None)
            if not theme_name:
                return fonts, colors
            xml = z.read(theme_name).decode("utf-8", "ignore")
        # 主题字体
        m = re.search(r"<a:majorFont>(.*?)</a:majorFont>", xml, re.S)
        if m:
            fonts["major"] = {
                "latin": _tag(m.group(1), "latin"),
                "ea": _tag(m.group(1), "ea"),
            }
        m = re.search(r"<a:minorFont>(.*?)</a:minorFont>", xml, re.S)
        if m:
            fonts["minor"] = {
                "latin": _tag(m.group(1), "latin"),
                "ea": _tag(m.group(1), "ea"),
            }
        # 主题色（clrScheme 前 12 色）
        m = re.search(r"<a:clrScheme[^>]*>(.*?)</a:clrScheme>", xml, re.S)
        if m:
            for name, val in re.findall(r"<a:(\w+)>.*?val=\"([0-9A-Fa-f]{6})\"", m.group(1)):
                colors.append({"name": name, "value": "#" + val.upper()})
    except Exception as e:
        sys.stderr.write("[template_inspect] 主题读取失败: %s\n" % e)
    return fonts, colors


def _tag(block, name):
    m = re.search(r'<a:%s[^>]*typeface="([^"]+)"' % name, block)
    return m.group(1) if m else None


def inspect(pptx_path):
    prs = Presentation(pptx_path)
    fonts, colors = _theme_fonts_colors(pptx_path)
    report = {
        "template": pptx_path,
        "slide_size": {"width_in": _emu_to_inch(prs.slide_width), "height_in": _emu_to_inch(prs.slide_height)},
        "theme_fonts": fonts,
        "theme_colors": colors,
        "masters": [],
    }
    for mi, master in enumerate(prs.slide_masters):
        m = {"name": master.name, "layouts": []}
        for li, layout in enumerate(master.slide_layouts):
            phs = []
            for ph in layout.placeholders:
                phs.append({
                    "idx": ph.placeholder_format.idx,
                    "type": PLACEHOLDER_TYPE.get(ph.placeholder_format.type, ph.placeholder_format.type),
                    "name": ph.name,
                    "left_in": _emu_to_inch(ph.left),
                    "top_in": _emu_to_inch(ph.top),
                    "width_in": _emu_to_inch(ph.width),
                    "height_in": _emu_to_inch(ph.height),
                })
            m["layouts"].append({"index": li, "name": layout.name, "placeholders": phs})
        report["masters"].append(m)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description="识别 PPT 模板结构")
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    report = inspect(args.template)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "status": "ok",
        "report": args.out,
        "masters": len(report["masters"]),
        "layouts": sum(len(m["layouts"]) for m in report["masters"]),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

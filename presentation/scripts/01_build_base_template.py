r"""
Step 1: Convert C:\ncTLCN\presentation\Theme_CNKT_chinhthuc_lite.thmx ->
        C:\ncTLCN\presentation\template\base_theme.pptx
via Microsoft PowerPoint COM (pywin32), preserving 100% Slide Master & 6 Layouts.
Then dissect base_theme.pptx -> C:\ncTLCN\presentation\data\theme_profile.json
and export 6 layout preview PNGs -> C:\ncTLCN\presentation\qa_renders\layouts\layout_0..5.png.
"""

import json
import os
import time
import winreg
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import win32com.client
from pptx import Presentation

BASE_DIR = Path(r"C:\ncTLCN\presentation")
THMX_PATH = BASE_DIR / "Theme_CNKT_chinhthuc_lite.thmx"
OUT_TEMPLATE = BASE_DIR / "template" / "base_theme.pptx"
OUT_PROFILE = BASE_DIR / "data" / "theme_profile.json"
OUT_LAYOUTS_DIR = BASE_DIR / "qa_renders" / "layouts"
TEMP_PREVIEW_PPTX = BASE_DIR / "template" / "_tmp_layout_preview.pptx"


def check_installed_fonts():
    found_9slide = []
    found_segoe = []
    for root_key, sub_path in [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"),
    ]:
        try:
            with winreg.OpenKey(root_key, sub_path) as k:
                i = 0
                while True:
                    try:
                        name, val, _ = winreg.EnumValue(k, i)
                        low = name.lower()
                        if "9slide" in low:
                            found_9slide.append(name)
                        if "segoe ui" in low:
                            found_segoe.append(name)
                        i += 1
                    except OSError:
                        break
        except OSError:
            pass
    return found_9slide, sorted(set(found_segoe))


def extract_theme_colors_and_fonts(thmx_path: Path):
    colors = {}
    fonts = {}
    with zipfile.ZipFile(thmx_path) as z:
        for tn in z.namelist():
            if "theme/theme" in tn and tn.endswith(".xml"):
                root = ET.fromstring(z.read(tn))
                clr = root.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}clrScheme")
                if clr is not None:
                    for ch in clr:
                        tag = ch.tag.split("}")[-1]
                        sub = list(ch)[0] if len(ch) else None
                        val = sub.attrib.get("val") or sub.attrib.get("lastClr") if sub is not None else None
                        if val:
                            colors[tag] = f"#{val}"
                fnt = root.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}fontScheme")
                if fnt is not None:
                    mj = fnt.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}majorFont/{http://schemas.openxmlformats.org/drawingml/2006/main}latin")
                    mn = fnt.find(".//{http://schemas.openxmlformats.org/drawingml/2006/main}minorFont/{http://schemas.openxmlformats.org/drawingml/2006/main}latin")
                    fonts["scheme_name"] = fnt.attrib.get("name", "")
                    fonts["major_theme_font"] = mj.attrib.get("typeface", "") if mj is not None else ""
                    fonts["minor_theme_font"] = mn.attrib.get("typeface", "") if mn is not None else ""
                break
    return colors, fonts


def build_base_pptx_and_export_layouts():
    assert THMX_PATH.exists(), f"Missing theme: {THMX_PATH}"
    OUT_TEMPLATE.parent.mkdir(parents=True, exist_ok=True)
    OUT_LAYOUTS_DIR.mkdir(parents=True, exist_ok=True)

    ppt = win32com.client.Dispatch("PowerPoint.Application")
    # Note: PowerPoint COM requires Visible=True on some Office builds; keep minimized/hidden if allowed
    try:
        ppt.Visible = True
    except Exception:
        pass

    pres = None
    try:
        # 1. Create blank 16:9 presentation, apply .thmx, save as base_theme.pptx
        pres = ppt.Presentations.Add(WithWindow=False)
        # 16:9 widescreen = 13.333 in x 7.5 in = 960 pt x 540 pt
        pres.PageSetup.SlideWidth = 960
        pres.PageSetup.SlideHeight = 540
        pres.ApplyTheme(str(THMX_PATH))

        # Remove any existing slides so base_theme.pptx is a clean 0-slide template
        while pres.Slides.Count > 0:
            pres.Slides(1).Delete()

        if OUT_TEMPLATE.exists():
            OUT_TEMPLATE.unlink()
        pres.SaveAs(str(OUT_TEMPLATE))
        print(f"[COM] Saved clean template: {OUT_TEMPLATE} ({OUT_TEMPLATE.stat().st_size:,} bytes)")

        # 2. Add 1 slide per CustomLayout and export PNG previews (1920x1080)
        n_layouts = pres.SlideMaster.CustomLayouts.Count
        print(f"[COM] Master has {n_layouts} CustomLayouts")
        for idx in range(1, n_layouts + 1):
            cl = pres.SlideMaster.CustomLayouts(idx)
            s = pres.Slides.AddSlide(idx, cl)
            out_png = OUT_LAYOUTS_DIR / f"layout_{idx - 1}.png"
            if out_png.exists():
                out_png.unlink()
            s.Export(str(out_png), "PNG", 1920, 1080)
            print(f"  Exported layout_{idx - 1}.png ({cl.Name!r}) -> {out_png.stat().st_size:,} bytes")

        pres.Close()
        pres = None
    finally:
        if pres is not None:
            try:
                pres.Close()
            except Exception:
                pass
        try:
            ppt.Quit()
        except Exception:
            pass
        time.sleep(0.5)


def dissect_base_template():
    prs = Presentation(str(OUT_TEMPLATE))
    sw_in = round(prs.slide_width.inches, 4)
    sh_in = round(prs.slide_height.inches, 4)
    sw_cm = round(prs.slide_width.cm, 2)
    sh_cm = round(prs.slide_height.cm, 2)

    colors, theme_fonts = extract_theme_colors_and_fonts(THMX_PATH)
    found_9slide, found_segoe = check_installed_fonts()
    use_font = theme_fonts.get("minor_theme_font") if found_9slide else "Segoe UI"

    layouts_info = []
    for idx, lo in enumerate(prs.slide_layouts):
        phs = []
        for ph in lo.placeholders:
            phs.append({
                "idx": ph.placeholder_format.idx,
                "type": str(ph.placeholder_format.type),
                "name": ph.name,
                "left_in": round(ph.left.inches, 3),
                "top_in": round(ph.top.inches, 3),
                "width_in": round(ph.width.inches, 3),
                "height_in": round(ph.height.inches, 3),
            })
        shapes_summary = []
        for sh in lo.shapes:
            if not sh.is_placeholder:
                shapes_summary.append({
                    "name": sh.name,
                    "shape_type": str(sh.shape_type),
                    "left_in": round(sh.left.inches, 3),
                    "top_in": round(sh.top.inches, 3),
                    "width_in": round(sh.width.inches, 3),
                    "height_in": round(sh.height.inches, 3),
                })
        layouts_info.append({
            "index": idx,
            "name": lo.name,
            "preview_png": f"qa_renders/layouts/layout_{idx}.png",
            "placeholders": phs,
            "non_placeholder_shapes": shapes_summary,
        })

    # Also inspect slide_master static shapes (logos / footer bars)
    master_shapes = []
    for sh in prs.slide_master.shapes:
        if not sh.is_placeholder:
            master_shapes.append({
                "name": sh.name,
                "shape_type": str(sh.shape_type),
                "left_in": round(sh.left.inches, 3),
                "top_in": round(sh.top.inches, 3),
                "width_in": round(sh.width.inches, 3),
                "height_in": round(sh.height.inches, 3),
            })

    profile = {
        "source_thmx": str(THMX_PATH),
        "base_template_pptx": str(OUT_TEMPLATE),
        "slide_size": {
            "width_in": sw_in,
            "height_in": sh_in,
            "width_cm": sw_cm,
            "height_cm": sh_cm,
            "aspect_ratio": "16:9",
        },
        "colors_hex": colors,
        "fonts": {
            "theme_scheme": theme_fonts,
            "installed_9slide_fonts": found_9slide,
            "installed_segoe_ui_count": len(found_segoe),
            "recommended_title_font": theme_fonts.get("major_theme_font") if found_9slide else "Segoe UI",
            "recommended_body_font": use_font,
            "fallback_reason": (
                "9Slide Fonts installed"
                if found_9slide
                else "9Slide Fonts not installed on Windows -> fallback to Segoe UI (native Vietnamese metrics)"
            ),
        },
        "safe_area_default_in": {
            "left": 0.55,
            "top": 1.15,
            "width": 12.23,
            "height": 5.75,
            "note": "To be refined after visual inspection of qa_renders/layouts/layout_0..5.png",
        },
        "slide_master_shapes": master_shapes,
        "layouts": layouts_info,
    }

    OUT_PROFILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PROFILE, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)
    print(f"[Profile] Saved {OUT_PROFILE}")
    print(f"  Slide size: {sw_in} x {sh_in} in ({sw_cm} x {sh_cm} cm)")
    print(f"  Recommended font: {profile['fonts']['recommended_body_font']} ({profile['fonts']['fallback_reason']})")
    print(f"  Layouts dissected: {len(layouts_info)}")
    for lo in layouts_info:
        print(f"    [{lo['index']}] {lo['name']!r}: {len(lo['placeholders'])} placeholders, {len(lo['non_placeholder_shapes'])} static shapes")


if __name__ == "__main__":
    build_base_pptx_and_export_layouts()
    dissect_base_template()

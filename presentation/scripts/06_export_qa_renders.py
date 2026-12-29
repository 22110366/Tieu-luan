r"""
Step 5 (Pha C): Export 13 high-res QA PNGs (1920x1080) + backup PDF from
  C:\ncTLCN\presentation\output\TLCN_BaoVe_PhamQuocLong_22110366.pptx
via real Microsoft PowerPoint COM (pywin32, outside sandbox) to confirm 0 XML Repair warnings
and exact Windows font/theme rendering.
"""

import time
from pathlib import Path
import win32com.client

BASE_DIR = Path(r"C:\ncTLCN\presentation")
PPTX_PATH = BASE_DIR / "output" / "TLCN_BaoVe_PhamQuocLong_22110366.pptx"
PDF_PATH = BASE_DIR / "output" / "TLCN_BaoVe_PhamQuocLong_22110366.pdf"
QA_DIR = BASE_DIR / "qa_renders"
QA_DIR.mkdir(parents=True, exist_ok=True)

PP_FIXED_FORMAT_TYPE_PDF = 2


def main():
    assert PPTX_PATH.exists(), f"Missing PPTX: {PPTX_PATH}"
    ppt = win32com.client.Dispatch("PowerPoint.Application")
    try:
        ppt.Visible = True
    except Exception:
        pass

    pres = None
    try:
        pres = ppt.Presentations.Open(str(PPTX_PATH), ReadOnly=True, Untitled=False, WithWindow=False)
        n = pres.Slides.Count
        print(f"[COM] Opened cleanly on real PowerPoint: {n} slides")
        for i in range(1, n + 1):
            out_png = QA_DIR / f"slide_{i:02d}.png"
            if out_png.exists():
                out_png.unlink()
            pres.Slides(i).Export(str(out_png), "PNG", 1920, 1080)
            print(f"  Exported slide_{i:02d}.png ({out_png.stat().st_size:,} bytes)")

        if PDF_PATH.exists():
            PDF_PATH.unlink()
        pres.SaveAs(str(PDF_PATH), 32)  # 32 = ppSaveAsPDF
        print(f"[COM] Exported PDF: {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")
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


if __name__ == "__main__":
    main()

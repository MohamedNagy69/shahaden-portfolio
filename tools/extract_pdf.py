"""Non-destructive extraction of artwork from 'book cover.pdf' (The Night Knight art book).
Writes into SN/_pdf-extract/. The PDF itself is never modified."""
import pymupdf as fitz, os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PDF = os.path.join(ROOT, "book cover.pdf")
OUT = os.path.join(ROOT, "_pdf-extract")
os.makedirs(OUT, exist_ok=True)
doc = fitz.open(PDF)

# (name, page, xref)  — embedded rasters, exported with alpha where present
XREFS = [
 ("title-logo", 0, 3534), ("layl-hero", 12, 3462),
 ("layl-turn-1", 13, 3469), ("layl-turn-2", 13, 3467), ("layl-turn-3", 13, 3468), ("layl-turn-4", 13, 3470), ("layl-wire", 13, 3471),
 ("layl-sketches", 14, 3475), ("dragon-hero", 15, 3402), ("dragon-front-a", 16, 3406), ("dragon-front-b", 16, 3407),
 ("dragon-side", 17, 3411), ("dragon-top", 17, 3412), ("dragon-wire-front", 18, 3418), ("dragon-wire-side", 18, 3419), ("dragon-wire-top", 18, 3420),
 ("dragon-sketches", 19, 3424),
 ("bg-orphanage-render", 31, 3319), ("bg-orphanage-sketch", 31, 3320),
 ("bg-village-render", 32, 3324), ("bg-village-sketch", 32, 3325),
 ("bg-forest-render", 33, 3330), ("bg-forest-sketch", 33, 3331),
 ("bg-cave-render", 34, 3336), ("bg-cave-sketch", 34, 3335),
 ("bg-lake-render", 35, 3297), ("bg-lake-sketch", 35, 3296),
 ("merch-tshirt", 49, 133), ("merch-sword", 49, 134),
]

def export(xref, path):
    pix = fitz.Pixmap(doc, xref)
    smask = doc.extract_image(xref).get("smask", 0)
    if pix.colorspace and pix.colorspace.n != 3:
        pix = fitz.Pixmap(fitz.csRGB, pix)
    if smask:
        m = fitz.Pixmap(doc, smask)
        pix = fitz.Pixmap(pix, m)
    pix.save(path)
    return pix.width, pix.height, bool(smask)

log = []
for name, pg, x in XREFS:
    p = os.path.join(OUT, f"p{pg:02d}_{name}.png")
    w, h, a = export(x, p)
    log.append({"file": os.path.basename(p), "page": pg, "xref": x, "w": w, "h": h, "alpha": a})

# Storyboards & composed pages: render page area at 200 dpi (keeps the designer's layout)
CLIPS = [(f"storyboard-{i-20}", i, None) for i in range(21, 28)] + [("color-scheme", 7, None), ("props", 29, None), ("cover-page", 0, None), ("closing", 52, None)]
for name, pg, clip in CLIPS:
    page = doc[pg]
    rects = [r for img in page.get_images() if img[0] != 115 for r in page.get_image_rects(img[0])]
    r = fitz.Rect(page.rect) if not rects or name in ("cover-page", "closing", "color-scheme") else fitz.Rect(rects[0])
    for rr in rects[1:]:
        if name not in ("cover-page", "closing", "color-scheme"): r |= rr
    if name not in ("cover-page", "closing", "color-scheme"): r = r + (-12, -12, 12, 12)
    pix = page.get_pixmap(dpi=200, clip=r & page.rect)
    p = os.path.join(OUT, f"p{pg:02d}_{name}.png"); pix.save(p)
    log.append({"file": os.path.basename(p), "page": pg, "render_dpi": 200, "w": pix.width, "h": pix.height})

json.dump(log, open(os.path.join(OUT, "_extract-log.json"), "w"), indent=1)
print(len(log), "files")

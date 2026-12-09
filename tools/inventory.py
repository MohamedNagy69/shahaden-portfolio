"""Write data/asset-inventory.json + .csv: every original asset, its metadata, project, and whether/how the site uses it.
Run after build.py (reads site/data/media-map.json to know which originals are published)."""
import json, os, glob, csv
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); PORT = os.path.dirname(HERE); ROOT = os.path.dirname(PORT)
used = {a["original"]: a for a in json.load(open(os.path.join(PORT, "site", "data", "media-map.json"), encoding="utf-8"))["assets"]}
cat = json.load(open(os.path.join(ROOT, "_behance-source", "behance-catalog.json"), encoding="utf-8"))
BH_PROJECT = {p["folder"]: p for p in cat["projects"]}
FOLDER_TO_ID = {"01-ibn-tulun-mosque-identity": "ibn-tulun-mosque", "02-box-store-motion": "box-store", "03-posters": "advertising-posters",
                "04-credit-cruella": "cruella-title-sequence", "05-cv-motion": "cv-motion", "06-lave-identity": "lave",
                "07-typography-lyric-video": "lyric-video", "08-book-cover-roman-emperors": "roman-emperors-cover"}

# documented reasons for originals that are intentionally not published
EXCLUDE = {
    "01-ibn-tulun-mosque-identity/23": "Closing 'Thanks' slide", "06-lave-identity/02": "Text-only brand story slide (copy used in case intro)",
    "06-lave-identity/05": "Text-only campaign slide (duplicate copy of 02)", "06-lave-identity/11": "Alternate indoor mockup (09 used)",
    "06-lave-identity/32": "Duplicate of 30 with presentation border", "06-lave-identity/42": "Closing 'Thanks' slide",
    "04-credit-cruella/02": "Third-party film still (actor portrait) — not the designer's work", "04-credit-cruella/05": "Song slide built on a film still",
    "04-credit-cruella/24": "Closing 'Thanks' slide", "05-cv-motion/03": "Personal data (date of birth)", "05-cv-motion/04": "Personal data (age)",
    "05-cv-motion/05": "Low design value (map)", "05-cv-motion/06": "Low design value (university icon)", "05-cv-motion/09": "Recap of other projects",
    "05-cv-motion/10": "Hobbies slide", "05-cv-motion/11": "Contact slide (older e-mail address)", "05-cv-motion/12": "Closing 'Thanks' frame",
    "03-posters/00": "Behance thumbnail — crop of 01", "03-posters/01": "Section cover (collage)",
}
for n in [8, 10, 12, 13, 14, 15, 16, 18, 20, 21]:
    EXCLUDE[f"04-credit-cruella/{n:02d}"] = "Before/after board not selected (8 of 18 shown; all on Behance)"
for n in [4, 6, 9, 11]:
    EXCLUDE[f"03-posters/{n:02d}"] = "Flat/mockup alternate of a poster that is shown"
PDF_EXCLUDE = {"p12_layl-hero": "Duplicate of turnaround front view", "p15_dragon-hero": "Low resolution (406 px)",
               "p16_dragon-front-a": "Low resolution (522 px)", "p16_dragon-front-b": "Low resolution (511 px)",
               "p34_bg-cave-sketch": "Cave shown as full render only", "p49_merch-sword": "Same sword shown in props sheet"}

LOCAL_PROJECT = "the-night-knight"
rows = []


def meta(path):
    im = Image.open(path); w, h = im.size
    o = "square" if abs(w - h) / max(w, h) < 0.03 else ("landscape" if w > h else "portrait")
    return {"format": (im.format or os.path.splitext(path)[1][1:]).upper(), "w": w, "h": h, "aspect": round(w / h, 4), "orientation": o,
            "frames": getattr(im, "n_frames", 1), "bytes": os.path.getsize(path)}


for path in sorted(glob.glob(os.path.join(ROOT, "*"))):
    if os.path.isdir(path):
        continue
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    if rel.lower().endswith(".pdf"):
        rows.append({"path": rel, "source": "local", "format": "PDF", "w": "", "h": "", "aspect": "", "orientation": "landscape (A4, 53 pages)", "frames": 53,
                     "bytes": os.path.getsize(path), "project": LOCAL_PROJECT, "type": "art book / production bible (Illustrator export)",
                     "status": "source — artwork extracted to _pdf-extract/", "notes": "Pages 9–10 are third-party reference moodboards: not extracted, not published."})
        continue
    m = meta(path)
    m.update({"path": rel, "source": "local", "project": LOCAL_PROJECT, "type": "final poster export",
              "status": "published" if rel in used else "unused", "notes": "WhatsApp re-export (compressed); originals not in folder"})
    rows.append(m)

for path in sorted(glob.glob(os.path.join(ROOT, "_pdf-extract", "*.png"))):
    rel = os.path.relpath(path, ROOT).replace("\\", "/"); key = os.path.splitext(os.path.basename(path))[0]
    m = meta(path)
    m.update({"path": rel, "source": "extracted from book cover.pdf", "project": LOCAL_PROJECT,
              "type": "page render" if "storyboard" in key or key in ("p00_cover-page", "p07_color-scheme", "p29_props", "p52_closing") else "embedded raster",
              "status": "published" if rel in used else "excluded", "notes": "" if rel in used else PDF_EXCLUDE.get(key, "")})
    rows.append(m)

for path in sorted(glob.glob(os.path.join(ROOT, "_behance-source", "*", "*"))):
    rel = os.path.relpath(path, ROOT).replace("\\", "/"); folder = rel.split("/")[1]; num = os.path.basename(path)[:2]
    m = meta(path)
    if m["h"] < 320 and folder == "06-lave-identity":
        note, status = "Presentation divider / section-title strip", "published" if rel in used else "excluded"
    elif os.path.basename(path).startswith("00_cover"):
        note, status = "Behance project thumbnail (808×632 crop)", "published" if rel in used else "excluded"
    else:
        status = "published" if rel in used else "excluded"
        note = "" if status == "published" else EXCLUDE.get(f"{folder}/{num}", "")
        if status == "excluded" and not note:
            note = "Not selected"
    m.update({"path": rel, "source": "behance", "project": FOLDER_TO_ID[folder], "type": "presentation board",
              "status": status, "notes": note + ("; single-frame GIF (static)" if m["format"] == "GIF" and m["frames"] == 1 else ""),
              "behance_url": BH_PROJECT[folder]["url"]})
    rows.append(m)

# ---- second batch, received 2026-12-09 (copy of "New folder (6)")
INC = "_incoming-2026-12-09"
INC_PDF = {"shahaden magdy_.pdf": ("the-night-knight", "graduation campaign deck (Canva, 15 pages)", "source — artwork extracted to _pdf-extract-2/graduation/"),
           "per.pdf": ("crystal-key", "game UI/UX case study (Figma export, 1 tall page)", "source — slides cut to _pdf-extract-2/crystal-key/"),
           "Olive Harvest Seasonal Worker Job Description by Slidesgo.pdf": ("advertising-posters / ama-sushi", "coursework deck 4VC014 (PowerPoint, 14 pages; Slidesgo template name)",
                                                                              "source — artwork extracted to _pdf-extract-2/coursework-4vc014/")}
INC_VIDEO = {"8.14.19": ("the-night-knight", "teaser trailer", "published — _video-source/the-night-knight--teaser.mp4"),
             "8.14.26": ("the-night-knight", "end credits", "published — _video-source/the-night-knight--credits.mp4"),
             "8.14.27": ("the-night-knight", "title animation", "published — _video-source/the-night-knight--title.mp4"),
             "8.17.48": ("ibn-tulun-mosque", "promo film", "published — CapCut watermark removed → _video-source/ibn-tulun-mosque.mp4"),
             "8.27.30": ("al-hadath-report", "Al Hadath news report", "published — authorship confirmed by the user 2026-12-09 → _video-source/al-hadath-report.mp4"),
             "8.29.38": ("box-store", "explainer animation", "published — trailing 1.3 s black trimmed → _video-source/box-store.mp4")}
for path in sorted(glob.glob(os.path.join(ROOT, INC, "*"))):
    rel = os.path.relpath(path, ROOT).replace("\\", "/"); name = os.path.basename(path)
    if name.lower().endswith(".pdf"):
        proj, typ, status = INC_PDF[name]
        rows.append({"path": rel, "source": "local (2026-12-09)", "format": "PDF", "bytes": os.path.getsize(path), "project": proj, "type": typ,
                     "status": status, "notes": "Student-ID page/slide and stock 'Materials' slides not extracted."})
    elif name.lower().endswith(".mp4"):
        proj, typ, status = next(v for k, v in INC_VIDEO.items() if k in name)
        rows.append({"path": rel, "source": "local (2026-12-09)", "format": "MP4", "bytes": os.path.getsize(path), "project": proj, "type": typ,
                     "status": status.split(" — ")[0], "notes": status})
    else:
        m = meta(path)
        m.update({"path": rel, "source": "local (2026-12-09)", "project": "the-night-knight", "type": "teaser export",
                  "status": "published" if rel in used else "excluded", "notes": "" if rel in used else "Duplicate of an image already on the site"})
        rows.append(m)

X2_NOTE = {"crystal-key/s00": "Shows the student ID — published as the cropped s00_cover.png", "crystal-key/s17": "Closing 'Thank you' slide",
           "crystal-key/_full": "Full-length render (cut into s00–s17)", "graduation/p14_sticker": "Same sword as p49_merch-sword (shown)",
           "graduation/p14_tshirt": "Same T-shirt as p49_merch-tshirt (shown)", "coursework-4vc014/p02_commercial-poster": "Already on site via Behance Posters (board 06)",
           "coursework-4vc014/p03_commercial-mockup": "Already on site via Behance Posters (board 07)",
           "coursework-4vc014/p04_awareness-2": "Already on site via Behance Posters (board 10)",
           "coursework-4vc014/p05_awareness-mockup-1": "Already on site via Behance Posters (board 11)"}
for path in sorted(glob.glob(os.path.join(ROOT, "_pdf-extract-2", "*", "*.png"))):
    rel = os.path.relpath(path, ROOT).replace("\\", "/"); key = "/".join(rel.split("/")[1:])[:-4]
    sub = key.split("/")[0]
    m = meta(path)
    proj = {"graduation": "the-night-knight", "crystal-key": "crystal-key"}.get(sub, "ama-sushi" if "trifold" in key or "diecut" in key or "flyer" in key else "advertising-posters")
    m.update({"path": rel, "source": "extracted from " + {"graduation": "shahaden magdy_.pdf", "crystal-key": "per.pdf"}.get(sub, "4VC014 deck"),
              "project": proj, "type": "slide / embedded raster", "status": "published" if rel in used else "excluded",
              "notes": "" if rel in used else X2_NOTE.get(key, "Duplicate of an image already on the site")})
    rows.append(m)

for path in sorted(glob.glob(os.path.join(ROOT, "_video-source", "**", "*.mp4"), recursive=True)):
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    rows.append({"path": rel, "source": "video", "format": "MP4", "bytes": os.path.getsize(path),
                 "project": os.path.basename(path).split("--")[0].replace(".mp4", "") if "/recordings/" not in rel else ("cv-motion" if "rec-1" in rel else "cruella-title-sequence"),
                 "type": "screen recording (raw)" if "/recordings/" in rel else "video source for build",
                 "status": "source" if "/recordings/" in rel else "published",
                 "notes": "Raw Snipping Tool capture; player bar, cursor and recorder overlay removed in the published cut" if "/recordings/" in rel else ""})

for path in sorted(glob.glob(os.path.join(ROOT, "_video-stills", "*.png"))):
    rel = os.path.relpath(path, ROOT).replace("\\", "/"); m = meta(path)
    m.update({"path": rel, "source": "frame from al-hadath-report.mp4", "project": "al-hadath-report", "type": "video still",
              "status": "published" if rel in used else "excluded", "notes": ""})
    rows.append(m)

for r in rows:
    if r["path"] in used:
        r["optimized"] = [f for _, f in used[r["path"]]["files"]]

out = os.path.join(PORT, "data")
json.dump({"generated": "2026-12-09", "root": "SN/", "count": len(rows), "assets": rows}, open(os.path.join(out, "asset-inventory.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
cols = ["path", "source", "project", "type", "format", "w", "h", "aspect", "orientation", "frames", "bytes", "status", "notes", "behance_url"]
with open(os.path.join(out, "asset-inventory.csv"), "w", newline="", encoding="utf-8-sig") as f:
    wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); wr.writeheader(); wr.writerows(rows)
from collections import Counter
print(len(rows), Counter(r["source"] for r in rows), Counter(r["status"] for r in rows))
print("unused:", [r["path"] for r in rows if r["status"] == "unused"])
print("excluded w/o note:", [r["path"] for r in rows if r["status"] == "excluded" and not r["notes"]])

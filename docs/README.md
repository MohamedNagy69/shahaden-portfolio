# Shahaden Ali — portfolio project

| Deliverable | File |
|---|---|
| 1. Asset inventory | `data/asset-inventory.csv` / `.json` (270 originals incl. PDFs and videos, with status and reason for each) · contact sheets in `docs/contact-sheets/` |
| 2–3. Specialty, positioning, categorisation and tiers | `docs/02-specialty-positioning.md` |
| 4. Creative direction | `docs/03-creative-direction.md` |
| 5. Project manifest | `data/projects.json` (the site is built from it) |
| 6–8. Site, responsive layouts, motion system | `site/` · `site/assets/css/site.css` · `site/assets/js/main.js` |
| 9. QC report | `docs/04-qc-report.md` |
| Behance discovery report | `docs/01-discovery-report.md` · catalogue in `../_behance-source/behance-catalog.json` |
| Original → optimized image map | `site/data/media-map.json` |

## Rebuild
    python tools/extract_pdf.py   # only if book cover.pdf changes
    python tools/build.py         # regenerates site/ from data/projects.json (needs ffmpeg for the videos)
    python tools/inventory.py     # refreshes the asset inventory

## Preview
    python -m http.server 8765 --directory site   →  http://localhost:8765

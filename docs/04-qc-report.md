# Quality-control report

Tested 2026-12-09 on a local server (`python -m http.server 8765 --directory portfolio/site`) in the Chromium-based browser pane of the Claude desktop app. Everything below was actually run unless it is listed under **Not tested**.

## Build
- `python tools/build.py`: 13 pages (home + 12 case studies), 219 source images → 652 WebP files, 23.9 MB in `site/media/`, plus 8 on-site videos (H.264/AAC, 1080p, faststart) with poster frames taken from the films.
- `python tools/inventory.py`: 180 original assets catalogued. All 179 images are published, and the PDF is the source the art-book images were extracted from. (Update 2026-12-09: on request, the 66 images that had been left out were restored, including dividers, thumbnails, "Thanks" slides and the personal-data CV frames.)
- Originals untouched. Generated files live only in `portfolio/site/media`, `_pdf-extract` and `_behance-source`. The original → optimized map is in `site/data/media-map.json`.

## Links and assets
| Check | Result |
|---|---|
| Crawl of all 12 pages, 659 unique local URLs (pages, images, srcset entries, videos, posters, links) | **0 broken** |
| `<img>` elements | 273. Every content image has alt text; the 20 empty `alt=""` are decorative (hover preview, next-project image, lightbox placeholder) |
| External links | Behance, Instagram and WhatsApp links open in a new tab with `rel="noopener"`. The Night Knight page has none, because it isn't on Behance |
| Console | No JS errors. The only 404s logged during QA came from my own test crawler mis-resolving `#top`, not from the site |

## Functional
| Feature | Result |
|---|---|
| Discipline filter | identity = 2, motion = 5, key-art = 4, editorial = 4, all = 9 ✔ |
| Filter deep link `?d=editorial` | Chip pre-selected, 4 rows ✔ |
| Lightbox | Opens on click, ←/→, Esc closes, focus returns to the thumbnail, page scroll restored ✔ |
| Mobile menu | Opens and closes; hidden from the accessibility tree when closed (bug found and fixed) ✔ |
| Horizontal Process (≥1024 px) | Scroll-linked, ends in the right place ✔ |
| Next-project links | Chain through all 9 case studies ✔ |
| RTL | Arabic slogan and title render in Reem Kufi with `dir="rtl"` ✔ |

## Responsive (visually inspected)
| Viewport | Result |
|---|---|
| Desktop 1440×900 | Hero, 4 features, index, About, Process, Contact and the Night Knight case ✔ |
| Tablet 768 | ✔. `scrollWidth` measures 778 because of a scaled reveal image inside an `overflow:hidden` frame. The page can't be scrolled sideways (`scrollX` stays 0), so nothing visible is affected |
| Mobile 375 | No horizontal overflow; hero, features, menu, Ibn Tulun case and RTL ✔ |

Layout bugs found and fixed during QA:
- The hero arch overlapped the name. The arch was moved right.
- The caption overlapped the poster. It was moved outside the arch.
- The letters of "ALI" were spread apart. They are now wrapped as one word.
- The Ibn Tulun cover cropped out its logo on mobile. Fixed with a focal point.
- The lightbox was too tall for short screens. It is now capped at `100dvh − 120px`.
- Monospace section labels were too small to read. Raised to 15 px.

## Performance (home page, localhost, cache cleared)
- DOMContentLoaded 137 ms · first contentful paint 180 ms · LCP 496 ms
- HTML 32 KB · CSS and JS hand-written with no frameworks · fonts ~182 KB (Google Fonts)
- 15 WebP requests on first load. Everything below the fold is lazy and served at the right size through `srcset`/`sizes`.
- These figures are from localhost. Real-network numbers will be slower, mostly because of fonts and the hero images.

## Accessibility
- Semantic landmarks, a skip link, one `h1` per page, alt text on all images, visible focus rings, tap targets of at least 44 px.
- Colour contrast is AA or better for all text tokens (see the creative direction doc).
- `prefers-reduced-motion` is handled in CSS and JS: the slideshow, parallax, ticker and horizontal scroll are turned off.
- The site works without JS: the `no-js` class shows all content, and filters fall back to showing every row.

## SEO
- `<title>`, meta description, Open Graph and Twitter tags on every page.
- JSON-LD `Person` on the home page and `CreativeWork` on each case study.

## Not tested / known limits
- **Other browsers.** Firefox and Safari/iOS were not run. View Transitions only work in Chromium; other browsers navigate normally without them.
- **Reduced motion** was checked in code only. The OS setting was not emulated.
- **Focus trap.** The mobile menu moves focus into itself and closes on Esc, but it doesn't trap Tab.
- **Screen readers** (NVDA, VoiceOver) were not run. Structure was checked through the accessibility tree only.
- **No real-network or Lighthouse run.**
- **No canonical URL, sitemap.xml or robots.txt yet.** These need the final domain.
- **Videos** for 4 projects link to Behance and aren't embedded.
- **Fonts** depend on Google Fonts. Each has a system fallback, but self-hosting would remove the third-party request.
- **The Night Knight posters** are compressed re-exports (WhatsApp, 1600 px), so on very large screens the hero is limited by source quality.

## Image sharpness audit (added 2026-12-09)
I measured every image on all 10 pages: its size on screen against the pixels it loads.
- **Fixed: wrong size picked.** Static `sizes` hints made the browser load an image that was too small wherever `object-fit: cover` crops a wide image into a tall frame (the hero arch, some covers). `main.js` now measures each image and sets `sizes` to the width it actually needs.
- **Fixed: images stretched beyond their source.** Gallery images are never shown more than 15% larger than their source width (`--nat`). Low-resolution case covers (the 808 px Behance thumbnails for Lyric Video and Box Store) are now shown at their true size beside the title instead of stretched full-bleed.
- **Result at 1× density (standard desktop): 0 images enlarged beyond their source and 0 wrong size picks.**
- **Remaining limit:** on 1.5× and 2× screens, the Behance boards (1400 px maximum) and the WhatsApp posters (1600 px) are shown slightly soft. Only higher-resolution originals can fix that.

## Update 2026-12-09 — videos and second batch of files

**Screen recordings (CV, Cruella).** The two Snipping Tool captures were cut so nothing of the player or desktop shows:
- Start and end trimmed to the film itself (CV 0–60.0 s; Cruella 7.1–96.85 s of the capture).
- The media-player bar appears at the end of both, so every frame is cropped to the area above the bar's shadow (1792 × 1008, centred, 16:9) and scaled to 1920 × 1080.
- The mouse pointer (last ~9 s of Cruella, ~1 s of CV) was detected frame by frame and painted out. The recorder's "×" button and "Discard recording" tooltip sat over a held title card, so that band was replaced with a clean plate from the same shot.
- Verified: frame scan of both finished files finds no pointer (the 9 hits were bright highlights in the footage, checked by eye); short fades added at the cuts.

**New videos.** Night Knight teaser, title animation and end credits; Ibn Tulun promo film (CapCut watermark removed from the top-left corner); Box Store explainer (1.3 s of trailing black trimmed). Every on-site video was played in the browser: all 7 load at 1920 × 1080 and advance. The Al Hadath news report was added as its own project once the user confirmed it is the designer's work (editing and motion graphics). It has no year, because the file carries no date, and its 4 stills are frames from the video (`_video-stills/`).

**New images (35).** Night Knight: 3 release social posts, indoor poster, roll-up, a teaser social post and a phone-feed mockup. New project *Crystal Key* (game UI/UX, 17 slides; the cover is cropped so the student ID is not shown). New project *AMA Sushi* (7 print pieces). Two new anti-smoking poster studies added to *Posters & Billboards*. Duplicates of images already on the site were skipped: the Dejavu poster, the pink STOP poster, the T-shirt, the sword sticker and 6 teaser re-exports. Each skipped file is listed with its reason in `data/asset-inventory.csv` (265 rows).

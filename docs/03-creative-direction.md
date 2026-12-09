# Creative direction: "Night Archive"

**Concept.** The site is the night sky of her own short film. Deep ink-blue surfaces stand in for the cave and the forest at night. Warm **ember** light is the accent, as in the lantern and sword glow of The Night Knight. **Crystal** blue is a cool secondary accent, as in the dragon's crystals. The **pointed arch** comes from the Ibn Tulun identity and from Night Knight's cave mouth. It is the one recurring shape, used as a window onto the work. Process material (storyboards, sketches, the props sheet) sits on **paper**: warm off-white panels that read like pages from the art book.

All tokens live in `site/assets/css/site.css` (`:root`).

## Colour

| Token | Value | Use |
|---|---|---|
| `--ink` | `#07091a` | Page background |
| `--ink-2` / `--ink-3` | `#0d1130` / `#161b45` | Raised surfaces, image placeholders, menu |
| `--bone` | `#f3eee4` | Primary text on ink |
| `--bone-dim` / `--bone-faint` | 64% / 14% bone | Secondary text / hairlines |
| `--paper` / `--paper-ink` | `#ebe2d0` / `#1c160f` | Process ("paper") sections and their text |
| `--ember` | `#e3ab4a` | Default accent: links, Arabic display, focus |
| `--crystal` | `#8fb6ff` | Secondary accent |
| per-project `accent` | in the manifest | Each case study sets `--accent` from its own palette |

Contrast checks:
- Bone on ink is about 17:1.
- Bone-dim on ink is about 7:1, which passes AA at body size.
- Ember on ink is about 9:1.

## Typography

| Role | Face | Notes |
|---|---|---|
| Display and body | **Bricolage Grotesque** (300–800) | Huge, tight (-0.06 em), uppercase for titles; the expressive voice |
| Accent | **Instrument Serif** (italic) | Roles, captions, the email link: the "storybook" voice |
| Data and labels | **JetBrains Mono** 12 px uppercase | Numbers, facts, chips, nav. The "archive index" voice |
| Arabic | **Reem Kufi** | The same typeface used in the Ibn Tulun identity, for the Arabic slogan and titles |

Sizes are fluid (`clamp()`): the hero name ranges from 64 px to 300 px and body text from 15 px to 17 px. Each face has a system fallback in its stack, so the site still reads if Google Fonts fails to load.

## Grid and spacing

- **12 columns**, with a fluid gutter `clamp(16px, 2.4vw, 32px)` and a 1440 px max width.
- Layouts are deliberately **asymmetric**:
  - the hero name spans the full width while the arch sits in columns 9–12
  - feature text and images offset each other
  - section heads start at column 3
- Spacing scale: `--s1` to `--s10` (4, 8, 12, 16, 24, 32, 48, 72, 112, 160 px).
- At 900 px and below, everything collapses to a single column with the same rhythm.

## Image rules

- **Never crop away meaning.** Covers use a per-project `cover_pos` focal point. For example, Ibn Tulun is set to 74% 40% so its logo stays visible on mobile.
- Aspect ratios always come from the source (`width`/`height` attributes plus a dominant-colour placeholder), so the layout doesn't shift while images load.
- Gallery layouts are chosen per section in the manifest:
  - `full`: hero shots
  - `row` / `grid`: families of formats
  - `pairs`: sketch → render
  - `turnaround`: character views on paper
  - `narrow`: tall boards
- Presentation chrome (dividers, "Thanks" slides, duplicate frames) was originally left out. On request it is now shown, in Behance order (Lave follows its Behance presentation exactly).
- Images are responsive WebP at 480, 960, 1600 and 2400 px, never upscaled past the source size. Images below the fold load lazily.

## Motion principles

1. **Slow in, quick to settle.** Motion uses `--ease-out cubic-bezier(.16,1,.3,1)` and lasts 0.6–1.2 s. Nothing bounces.
2. **Motion means depth or story, never decoration.** The motions used are:
   - the arch slideshow (Ken Burns plus a crossfade, like a film teaser)
   - pointer parallax inside the arch
   - depth parallax on feature images
   - a scroll-linked ticker
   - a horizontal Process "film strip" (≥1024 px)
3. **Reveal once.** Elements rise and unmask when they enter the viewport, using IntersectionObserver, and don't animate again.
4. **Touch parity.** Hover previews and the custom cursor appear only on fine pointers. Touch devices get tap targets of at least 44 px and swipe in the lightbox.
5. **Reduced motion is respected.** `prefers-reduced-motion: reduce` turns off the slideshow, parallax, ticker motion and horizontal scroll, and shows everything statically. JS also checks the media query.
6. **Page transitions.** Cross-document View Transitions (`@view-transition`) crossfade between pages where the browser supports them. Elsewhere navigation behaves normally.

## Interaction inventory

| Interaction | Where | Fallback |
|---|---|---|
| Discipline filter with `?d=` URL state | Home index | With no JS, all rows show |
| Floating image preview on row hover | Home index (fine pointer) | None needed |
| Lightbox (`<dialog>`, ←/→, Esc, swipe, focus return) | Case studies | Images are plain links to the WebP |
| Mobile menu (focus moves into the menu, Esc closes and returns focus) | ≤900 px | — |
| Live Cairo clock | Header | Static "Cairo" label |

## Voice

Copy is short, factual and in the designer's own framing. It describes what is in the files and nothing more. There are no invented clients, metrics or awards, and no skill bars. Unknowns are written as "Not stated".

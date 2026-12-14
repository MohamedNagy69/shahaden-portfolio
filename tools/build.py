"""Build the portfolio site from data/projects.json.

  python tools/build.py          -> optimize media (cached) + write site/*.html
Steps
  1. Resolve every asset ref in the manifest to an original file (never modified).
  2. Write responsive WebP copies into site/media/<project>/ (skips files already built).
  3. Write site/data/media-map.json (original -> optimized mapping, dimensions).
  4. Render index.html and work/<id>.html from the manifest.
"""
import json, os, re, glob, html, sys, shutil, subprocess
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = os.path.dirname(HERE)
ROOT = os.path.dirname(PORT)                      # SN/
SITE = os.path.join(PORT, "site")


def asset_v(rel):
    import hashlib
    with open(os.path.join(SITE, rel), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:10]
MEDIA = os.path.join(SITE, "media")
VIDEO_SRC = os.path.join(ROOT, "_video-source")   # drop <project-id>.mp4/.mov/... here; originals are never modified
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")


def video_for(pid, slug=""):
    """Site-relative path of a web-ready MP4, transcoded from _video-source/<pid>.* (main) or <pid>--<slug>.* (extra clips)."""
    base = pid + ("--" + slug if slug else "")
    srcs = [f for f in glob.glob(os.path.join(VIDEO_SRC, glob.escape(base) + ".*")) if f.lower().endswith(VIDEO_EXT)]
    if not srcs:
        return None
    src = srcs[0]
    rel = f"media/{pid}/{slug or 'video'}.mp4"
    out = os.path.join(SITE, rel)
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(src):
        return rel
    ff = shutil.which("ffmpeg")
    if not ff:
        raise SystemExit("ffmpeg not found — needed to prepare " + src)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    # H.264/AAC, max 1920 px wide, never upscaled, streaming-ready (faststart)
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", src, "-map", "0:v:0", "-map", "0:a:0?",
                    "-vf", "scale='min(1920,iw)':-2", "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
    print(f"  video: {os.path.basename(src)} -> {rel} ({os.path.getsize(out) / 1e6:.1f} MB)")
    return rel


def poster_for(vid_rel, t):
    """JPEG still taken from the web video at t seconds (regenerated when the video or the time changes)."""
    out_rel = vid_rel[:-4] + "-poster.jpg"
    out, src = os.path.join(SITE, out_rel), os.path.join(SITE, vid_rel)
    stamp = out + ".t"
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(src) and os.path.exists(stamp) and open(stamp).read() == str(t):
        return out_rel
    subprocess.run([shutil.which("ffmpeg"), "-y", "-loglevel", "error", "-ss", str(t), "-i", src, "-frames:v", "1", "-q:v", "3", out], check=True)
    open(stamp, "w").write(str(t))
    return out_rel


def videos_of(p):
    """[(rel, label, poster_rel|None)] for a project — manifest 'videos' list, else the single main video."""
    specs = p.get("videos") or [{"slug": "", "label": p.get("video_label", "Film")}]
    res = []
    for v in specs:
        rel = video_for(p["id"], v.get("slug", ""))
        if rel:
            res.append((rel, v.get("label", "Film"), poster_for(rel, v["poster"]) if "poster" in v else None))
    return res


WIDTHS = [480, 960, 1600, 2400]

data = json.load(open(os.path.join(PORT, "data", "projects.json"), encoding="utf-8"))
D = data["designer"]
DISC = {d["id"]: d for d in data["disciplines"]}
PROJECTS = data["projects"]
N_IMG = len({a["ref"] for p in PROJECTS for s in p["sections"] for a in s["assets"]})
esc = lambda s: html.escape(str(s), quote=True)


# ---------------------------------------------------------------- media
def resolve(ref):
    kind, _, val = ref.partition(":")
    if kind == "local":
        p = os.path.join(ROOT, f"WhatsApp Image 2026-12-08 at {val}.jpeg")
    elif kind == "pdf":
        p = os.path.join(ROOT, "_pdf-extract", val + ".png")
    elif kind == "x2":                                   # second PDF batch: _pdf-extract-2/<set>/<name>.png
        p = os.path.join(ROOT, "_pdf-extract-2", val + ".png")
    elif kind == "still":                                # frames taken from a video: _video-stills/<name>.png
        p = os.path.join(ROOT, "_video-stills", val + ".png")
    elif kind == "new":                                  # files received 2026-12-09
        p = os.path.join(ROOT, "_incoming-2026-12-09", val)
    elif kind == "bh":
        folder, num = val.split("/")
        hits = glob.glob(os.path.join(ROOT, "_behance-source", folder, f"{num}_*"))
        if len(hits) != 1:
            raise SystemExit(f"ref {ref}: {len(hits)} matches")
        p = hits[0]
    else:
        raise SystemExit("bad ref " + ref)
    if not os.path.exists(p):
        raise SystemExit("missing " + p)
    return p


def slug(ref):
    return re.sub(r"[^a-z0-9]+", "-", ref.lower()).strip("-")


MAP = {}


def media(ref, project_id):
    if ref in MAP:
        return MAP[ref]
    src = resolve(ref)
    im = Image.open(src)
    im.seek(0)
    W, H = im.size
    alpha = im.mode in ("RGBA", "LA", "P") and (im.mode != "P" or "transparency" in im.info)
    im = im.convert("RGBA" if alpha else "RGB")
    # average colour (placeholder while loading)
    px = im.convert("RGB").resize((1, 1), Image.LANCZOS).getpixel((0, 0))
    color = "#%02x%02x%02x" % px
    widths = [w for w in WIDTHS if w < W] + [min(W, WIDTHS[-1])]
    out_dir = os.path.join(MEDIA, project_id)
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for w in sorted(set(widths)):
        name = f"{slug(ref)}-{w}.webp"
        dst = os.path.join(out_dir, name)
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            h = round(H * w / W)
            r = im if w == W else im.resize((w, h), Image.LANCZOS)
            r.save(dst, "WEBP", quality=82 if w < 1600 else 80, method=6)
        files.append((w, f"media/{project_id}/{name}"))
    rec = {"ref": ref, "original": os.path.relpath(src, ROOT).replace("\\", "/"), "w": W, "h": H,
           "alpha": alpha, "color": color, "files": files}
    MAP[ref] = rec
    return rec


def img(ref, pid, alt, sizes="100vw", cls="", eager=False, prefix="", style=""):
    m = media(ref, pid)
    srcset = ", ".join(f"{prefix}{f} {w}w" for w, f in m["files"])
    mid = next((f for w, f in m["files"] if w >= 960), m["files"][-1][1])
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img class="{cls}" src="{prefix}{mid}" srcset="{srcset}" sizes="{sizes}" width="{m["w"]}" height="{m["h"]}" '
            f'alt="{esc(alt)}" decoding="async" {load} style="--ph:{m["color"]};{style}">')


def ar(ref, pid):
    m = media(ref, pid)
    return m["w"] / m["h"]


# ---------------------------------------------------------------- shared chrome
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,300..800&family=Instrument+Serif:ital@0;1'
         '&family=JetBrains+Mono:wght@400;500&family=Reem+Kufi:wght@400..700&display=swap" rel="stylesheet">')


def head(title, desc, prefix="", og=None, jsonld=None):
    ogimg = f'<meta property="og:image" content="{prefix}{og}">' if og else ""
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    return f"""<!doctype html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#07091a">
<meta property="og:type" content="website"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">{ogimg}
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
{FONTS}
<link rel="stylesheet" href="{prefix}assets/css/site.css?v={asset_v('assets/css/site.css')}">
<script>/* hold the home hero until the "design build" intro starts; fail-safe releases it */(function(d){{if(!matchMedia("(prefers-reduced-motion: reduce)").matches)d.classList.add("bfx-hold");setTimeout(function(){{d.classList.add("bfx-free")}},5000)}})(document.documentElement)</script>
{ld}
</head>"""


def header(prefix="", here="home"):
    home = f"{prefix}index.html"
    links = [("Work", f"{home}#work"), ("Index", f"{home}#index"), ("About", f"{home}#about"), ("Process", f"{home}#process"), ("Contact", f"{home}#contact")]
    nav = "".join(f'<a href="{u}">{t}</a>' for t, u in links)
    mnav = "".join(f'<a href="{u}" style="--i:{i}"><span class="mono">0{i+1}</span>{t}</a>' for i, (t, u) in enumerate(links))
    return f"""<a class="skip" href="#main">Skip to content</a>
<div class="cursor" aria-hidden="true"><span class="cursor__label"></span></div>
<header class="site-head" data-head>
  <a class="brand" href="{home}" aria-label="Shahaden Ali — home">
    <svg class="brand__arch" viewBox="0 0 20 26" aria-hidden="true"><path d="M1 25V11a9 9 0 0 1 18 0v14" fill="none" stroke="currentColor" stroke-width="2"/><path d="M10 7v18" stroke="currentColor" stroke-width="2"/></svg>
    <span>Shahaden Ali</span>
  </a>
  <nav class="site-nav" aria-label="Main">{nav}</nav>
  <p class="site-status mono"><span class="dot" aria-hidden="true"></span>Available · Cairo <time data-clock>--:--</time></p>
  <button class="menu-btn" aria-expanded="false" aria-controls="menu" data-menu-btn><span>Menu</span></button>
</header>
<div class="menu" id="menu" data-menu hidden>
  <nav aria-label="Mobile">{mnav}</nav>
  <p class="mono menu__foot">{esc(D['location'])} · <a href="mailto:{esc(D['contact']['email'])}">{esc(D['contact']['email'])}</a></p>
</div>"""


def footer(prefix=""):
    n_img = N_IMG
    return f"""<footer class="site-foot">
  <p class="mono">© 2026 {esc(D['name'])}</p>
  <p class="mono">Archive: {len(PROJECTS)} projects · {n_img} images</p>
  <a class="mono site-foot__cv" href="{prefix}assets/cv/Shahaden-Ali-CV.pdf" download="Shahaden-Ali-CV.pdf" type="application/pdf">Download CV ↓</a>
  <a class="mono" href="#top" data-top>Back to top ↑</a>
</footer>
<dialog class="lightbox" data-lightbox aria-label="Image viewer">
  <button class="lightbox__close mono" data-lb-close>Close ✕</button>
  <button class="lightbox__nav lightbox__prev" data-lb-prev aria-label="Previous image">←</button>
  <figure><img alt="" data-lb-img><figcaption class="mono" data-lb-cap></figcaption></figure>
  <button class="lightbox__nav lightbox__next" data-lb-next aria-label="Next image">→</button>
</dialog>
<script src="{prefix}assets/js/main.js?v={asset_v('assets/js/main.js')}" defer></script>
</body>
</html>"""


def disc_labels(p):
    return " · ".join(DISC[d]["label"] for d in p["disciplines"])


# ---------------------------------------------------------------- home
def split_word(word, cls="ch"):
    return "".join(f'<span class="{cls}" style="--i:{i}">{esc(c)}</span>' for i, c in enumerate(word))


def hero():
    slides = [("the-night-knight", "local:12.02.41 PM (1)", "50% 40%", "The Night Knight — teaser"),
              ("ibn-tulun-mosque", "bh:01-ibn-tulun-mosque-identity/01", "92% 50%", "Ibn Tulun Mosque — identity"),
              ("lave", "bh:06-lave-identity/14", "2% 50%", "Lave — campaign"),
              ("the-night-knight", "local:12.01.36 PM", "50% 45%", "The Night Knight — key art"),
              ("roman-emperors-cover", "bh:08-book-cover-roman-emperors/02", "16% 50%", "Chronicle of the Roman Emperors — cover")]
    figs = "".join(
        f'<a class="hero__slide{" is-on" if i == 0 else ""}" href="work/{pid}.html" data-caption="{esc(cap)}" tabindex="{0 if i == 0 else -1}">'
        f'{img(ref, pid, cap, sizes="(min-width: 900px) 34vw, 70vw", eager=(i == 0), style=f"object-position:{pos}")}</a>'
        for i, (pid, ref, pos, cap) in enumerate(slides))
    return f"""<section class="hero" id="top" aria-label="Introduction">
  <p class="hero__kicker mono" data-fade>Portfolio — 2021 → 2026<br>Cairo, Egypt</p>
  <h1 class="hero__name" aria-label="Shahaden Ali">
    <span class="hero__line" aria-hidden="true">{split_word("Shahaden")}</span>
    <span class="hero__line hero__line--2" aria-hidden="true"><span class="hero__word">{split_word("Ali")}</span><em class="hero__role serif">graphic designer<br>& 3D storyteller</em></span>
  </h1>
  <div class="hero__archwrap">
    <div class="hero__arch" data-arch>{figs}</div>
    <p class="hero__cap mono" data-hero-cap>The Night Knight — teaser</p>
  </div>
  <p class="hero__statement serif" data-fade>I build worlds — <em>then give them</em> a logo, a poster and a pulse.</p>
  <ul class="hero__disc mono" data-fade>{''.join(f'<li><a href="#index" data-filter-link="{d["id"]}">{esc(d["label"])}</a></li>' for d in data["disciplines"])}</ul>
  <a class="hero__scroll mono" href="#work" data-fade><span class="hero__scroll-line" aria-hidden="true"></span>Enter the archive</a>
</section>
<div class="ticker" aria-hidden="true"><div class="ticker__track" data-ticker>{''.join(f'<span>{esc(d["label"])}</span><span class="ticker__star">✦</span>' for d in data["disciplines"] * 3)}</div></div>"""


def feature(p, i):
    pid = p["id"]
    c = p["card"]
    big_sizes = "(min-width: 900px) 62vw, 100vw"
    small_sizes = "(min-width: 900px) 26vw, 50vw"
    ar_html = f'<p class="feature__ar" lang="ar" dir="rtl">{esc(p["title_ar"])}</p>' if p.get("title_ar") else ""
    media_html = f'<div class="feature__m1" data-reveal="clip">{img(c[0], pid, p["title"] + " — key visual", big_sizes)}</div>'
    if len(c) > 1:
        media_html += f'<div class="feature__m2" data-reveal="clip" data-depth="0.12">{img(c[1], pid, p["title"] + " — detail", small_sizes)}</div>'
    if len(c) > 2:
        media_html += f'<div class="feature__m3" data-reveal="clip" data-depth="-0.08">{img(c[2], pid, p["title"] + " — detail", small_sizes)}</div>'
    return f"""<article class="feature feature--{pid}" style="--accent:{p['accent']}">
  <a class="feature__link" href="work/{pid}.html" data-cursor="View case" aria-label="{esc(p['title'])} — view case study"></a>
  <div class="feature__text">
    <p class="feature__num mono" data-reveal>{p['number']} / {p['year']}</p>
    <h3 class="feature__title" data-reveal>{esc(p['title'])}</h3>
    {ar_html}
    <p class="feature__sub serif" data-reveal>{esc(p['subtitle'])}</p>
    <p class="feature__disc mono" data-reveal>{esc(disc_labels(p))}</p>
    <span class="feature__cta mono" data-reveal>Open case <span aria-hidden="true">→</span></span>
  </div>
  <div class="feature__media">{media_html}</div>
</article>"""


def index_list():
    counts = {d["id"]: sum(d["id"] in p["disciplines"] for p in PROJECTS) for d in data["disciplines"]}
    chips = f'<button class="chip" aria-pressed="true" data-filter="all">All <sup>{len(PROJECTS)}</sup></button>' + "".join(
        f'<button class="chip" aria-pressed="false" data-filter="{d["id"]}">{esc(d["label"])} <sup>{counts[d["id"]]}</sup></button>'
        for d in data["disciplines"])
    blurbs = "".join(f'<p class="index__blurb serif" data-blurb="{d["id"]}" hidden>{esc(d["blurb"])}</p>' for d in data["disciplines"])
    rows = ""
    for p in PROJECTS:
        m = media(p["cover"], p["id"])
        prev = next(f for w, f in m["files"] if w >= 480)
        video = ('<span class="tag">Film</span>' if videos_of(p) else
                 '<span class="tag">Video on Behance</span>' if p.get("video_on_behance") else "")
        rows += f"""<li class="row" data-disc="{' '.join(p['disciplines'])}">
  <a href="work/{p['id']}.html" data-preview="{prev}" data-cursor="Open">
    <span class="row__num mono">{p['number']}</span>
    <span class="row__title">{esc(p['title'])}</span>
    <span class="row__sub serif">{esc(p['subtitle'])}</span>
    <span class="row__disc mono">{esc(disc_labels(p))} {video}</span>
    <span class="row__year mono">{p.get('year') or '—'}</span>
  </a>
</li>"""
    return f"""<section class="index" id="index" aria-labelledby="index-h">
  <div class="sec-head">
    <p class="mono sec-head__n">(02)</p>
    <h2 id="index-h" class="sec-head__t" data-reveal>Explore by discipline</h2>
  </div>
  <div class="index__filters" role="group" aria-label="Filter projects by discipline">{chips}</div>
  {blurbs}
  <ol class="index__list" data-index-list>{rows}</ol>
  <p class="index__empty mono" hidden data-empty>No projects in this discipline yet.</p>
  <div class="index__preview" aria-hidden="true" data-preview-box><img alt=""></div>
</section>"""


def about():
    sketch = img("pdf:p14_layl-sketches", "the-night-knight", "Pencil sketches of Layl, the film's hero — turnaround and expressions.", "(min-width: 900px) 40vw, 100vw")
    return f"""<section class="about paper" id="about" aria-labelledby="about-h">
  <div class="sec-head">
    <p class="mono sec-head__n">(03)</p>
    <h2 id="about-h" class="sec-head__t" data-reveal>About</h2>
  </div>
  <div class="about__grid">
    <p class="about__lead serif" data-reveal>Shahaden Ali is a Cairo-based designer who works the way a film crew does — <em>story first</em>, then character, world, light, and only then the poster.</p>
    <div class="about__body">
      <p data-reveal>Designing since {D['since']}, she moves across branding, graphic design, motion graphics and 3D. Her university short film, <a href="work/the-night-knight.html">The Night Knight</a>, shows the whole range in one project: she directed it, modelled its characters in Blender, storyboarded every shot, drew its blackletter title, and ran its teaser and release campaign.</p>
      <p data-reveal>The same instinct shapes her identities. <a href="work/ibn-tulun-mosque.html">Ibn Tulun Mosque</a> turns an Abbasid minaret into a bilingual Arabic–English system; <a href="work/lave.html">Lave</a> builds a lavender-on-stone world for a clean-beauty brand. History, night light and handmade drawing keep returning — in her own words, she wants work that does not just catch the eye but holds attention.</p>
    </div>
    <figure class="about__fig" data-reveal="clip">{sketch}<figcaption class="mono">Her hand — sketches for Layl, The Night Knight</figcaption></figure>
    <dl class="about__facts">
      <div><dt class="mono">Focus</dt><dd>3D & motion storytelling · Brand identity · Key art & campaigns</dd></div>
      <div><dt class="mono">Also</dt><dd>Editorial & book covers · Packaging & print collateral · Social media</dd></div>
      <div><dt class="mono">Tools</dt><dd>{' · '.join(D['tools'])}</dd></div>
      <div><dt class="mono">Study</dt><dd>{esc(D['education'])}</dd></div>
      <div><dt class="mono">Languages of the work</dt><dd>English · <span lang="ar" dir="rtl" class="ar">العربية</span></dd></div>
    </dl>
  </div>
</section>"""


def process():
    steps = [
        ("Story", "Every project starts with a sentence it must prove. For the film: don't judge anything by its appearance.", "pdf:p00_title-logo", "The Night Knight title lettering"),
        ("Sketch", "Pencil first — characters, expressions and places drawn by hand before any software opens.", "pdf:p14_layl-sketches", "Character sketches for Layl"),
        ("Storyboard", "Shot by shot: scene, shot size and camera move written under each frame.", "pdf:p25_storyboard-5", "Storyboard sheet with shot notes"),
        ("Build", "Clean, low-poly topology in Blender so characters rig and animate well.", "pdf:p18_dragon-wire-front", "Dragon wireframe in Blender"),
        ("Light", "Night-blue light, crystal glints and one warm accent — the mood is designed, not found.", "pdf:p34_bg-cave-render", "Lit 3D render of the cave"),
        ("Launch", "One story, many formats: teaser, release poster, social, merch.", "local:12.02.33 PM", "Teaser poster with the dragon's eye"),
    ]
    items = "".join(f"""<li class="step">
  <p class="step__n mono">{i+1:02d}</p>
  <h3 class="step__t">{t}</h3>
  <p class="step__d">{esc(d)}</p>
  <figure class="step__fig">{img(ref, 'the-night-knight', alt, '(min-width: 1024px) 30vw, 90vw')}</figure>
</li>""" for i, (t, d, ref, alt) in enumerate(steps))
    return f"""<section class="process" id="process" aria-labelledby="process-h" data-process>
  <div class="process__sticky">
    <div class="sec-head">
      <p class="mono sec-head__n">(04)</p>
      <h2 id="process-h" class="sec-head__t">How a world gets built</h2>
      <p class="process__note mono">Process, shown through The Night Knight</p>
    </div>
    <ol class="process__track" data-process-track>{items}</ol>
    <div class="process__bar" aria-hidden="true"><span data-process-bar></span></div>
  </div>
</section>"""


def contact(prefix=""):
    c = D["contact"]
    tel = re.sub(r"[^+0-9]", "", c["phone"])
    return f"""<section class="contact" id="contact" aria-labelledby="contact-h">
  <p class="mono sec-head__n">(05)</p>
  <h2 id="contact-h" class="contact__t"><span data-reveal>Let's build</span> <span data-reveal><em class="serif">the next</em> world.</span></h2>
  <a class="contact__mail" href="mailto:{esc(c['email'])}" data-cursor="Write">{esc(c['email'])}</a>
  <ul class="contact__links mono">
    <li><a href="{esc(c['behance'])}" target="_blank" rel="noopener">Behance ↗</a></li>
    <li><a href="{esc(c['instagram'])}" target="_blank" rel="noopener">Instagram ↗</a></li>
    <li><a href="tel:{tel}">{esc(c['phone'])}</a></li>
    <li><a href="https://wa.me/{tel.lstrip('+')}" target="_blank" rel="noopener">WhatsApp ↗</a></li>
  </ul>
  <p class="contact__note serif">Open to freelance and full-time work — identities, key art, motion and 3D.</p>
</section>"""


def build_index():
    feats = [p for p in PROJECTS if p.get("featured")]
    jsonld = {"@context": "https://schema.org", "@type": "Person", "name": D["name"], "jobTitle": D["role"],
              "address": {"@type": "PostalAddress", "addressLocality": "Cairo", "addressCountry": "EG"},
              "sameAs": [D["contact"]["behance"], D["contact"]["instagram"]],
              "knowsAbout": ["Brand identity", "3D animation", "Motion graphics", "Key art", "Editorial design"]}
    og = media("local:12.02.33 PM", "the-night-knight")["files"][-2][1]
    out = head("Shahaden Ali — Graphic Designer & 3D Storyteller, Cairo",
               "Portfolio of Shahaden Ali: brand identities, 3D animated film, key art, motion and editorial design from Cairo, Egypt.",
               og=og, jsonld=jsonld)
    out += '<body class="home">' + header() + '<main id="main">' + hero()
    out += f"""<section class="work" id="work" aria-labelledby="work-h">
  <div class="sec-head">
    <p class="mono sec-head__n">(01)</p>
    <h2 id="work-h" class="sec-head__t" data-reveal>Selected work</h2>
    <p class="sec-head__aside serif" data-reveal>Four projects, four ways of telling a story — a film, a landmark, a brand and a title sequence.</p>
  </div>
  {''.join(feature(p, i) for i, p in enumerate(feats))}
</section>"""
    out += index_list() + about() + process() + contact() + "</main>" + footer()
    open(os.path.join(SITE, "index.html"), "w", encoding="utf-8").write(out)


# ---------------------------------------------------------------- case pages
NAT_UPSCALE = 1.15   # never show an image more than 15% larger than its source pixels


def gallery(sec, p, si, all_imgs):
    pid = p["id"]
    lay = sec.get("layout", "full")
    assets = sec["assets"]

    def fig(a, sizes, cls="g-item", style="", label=None):
        all_imgs.append(a)
        style = f'--nat:{round(media(a["ref"], pid)["w"] * NAT_UPSCALE)}px;' + style
        bg = f' style="--bg:{a["bg"]};{style}"' if a.get("bg") else (f' style="{style}"' if style else "")
        lab = f'<figcaption class="g-label mono">{esc(label)}</figcaption>' if label else ""
        return (f'<figure class="{cls}"{bg} data-reveal="clip"><button class="g-open" data-lb="{len(all_imgs)-1}" aria-label="Enlarge: {esc(a["alt"])}">'
                f'{img(a["ref"], pid, a["alt"], sizes, prefix="../")}</button>{lab}</figure>')

    if lay == "full":
        body = "".join(fig(a, "(min-width: 1400px) 1320px, 94vw") for a in assets)
        return f'<div class="g g--full">{body}</div>'
    if lay == "narrow":
        return f'<div class="g g--narrow">{"".join(fig(a, "(min-width: 800px) 720px, 94vw") for a in assets)}</div>'
    if lay in ("row", "turnaround"):
        tot = sum(ar(a["ref"], pid) for a in assets)
        body = "".join(fig(a, f"(min-width: 900px) {round(ar(a['ref'], pid) / tot * 92)}vw, 94vw", style=f"--ar:{ar(a['ref'], pid):.4f}") for a in assets)
        return f'<div class="g g--row{" g--turn" if lay == "turnaround" else ""}{" g--keep" if sec.get("keep_row") else ""}">{body}</div>'
    if lay == "grid":
        cols = sec.get("cols", 2)
        return f'<div class="g g--grid" style="--cols:{cols}">{"".join(fig(a, f"(min-width: 900px) {round(92 / cols)}vw, 94vw") for a in assets)}</div>'
    if lay == "pairs":
        out = ""
        for k in range(0, len(assets), 2):
            pair = assets[k:k + 2]
            tot = sum(ar(a["ref"], pid) for a in pair)
            out += '<div class="g g--row g--pair">' + "".join(
                fig(a, f"(min-width: 900px) {round(ar(a['ref'], pid) / tot * 92)}vw, 94vw", style=f"--ar:{ar(a['ref'], pid):.4f}", label=a.get("label")) for a in pair) + "</div>"
        return out
    raise SystemExit("layout " + lay)


def build_case(p, nxt):
    pid = p["id"]
    cover = media(p["cover"], pid)
    all_imgs = []
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    secs, n = "", 0
    for si, sec in enumerate(p["sections"]):
        title = ""
        if sec.get("title"):
            title = f'<header class="cs-sec__head"><p class="mono">{letters[n]}</p><h2 data-reveal>{esc(sec["title"])}</h2>' + (
                f'<p class="cs-sec__note serif" data-reveal>{esc(sec["note"])}</p>' if sec.get("note") else "") + "</header>"
            n += 1
        secs += f'<section class="cs-sec{" paper" if sec.get("paper") else ""}{" cs-sec--cont" if not sec.get("title") else ""}">{title}{gallery(sec, p, si, all_imgs)}</section>'

    facts = ([("Year", p["year"])] if p.get("year") else []) + [("Discipline", disc_labels(p))] + ([("Tools", " · ".join(p["tools"]))] if p.get("tools") else [])
    facts += [tuple(f) for f in p.get("facts", [])]
    facts += [tuple(c) for c in p.get("credits", [])]
    dl = "".join(f'<div><dt class="mono">{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in facts)
    links = ""
    vids = videos_of(p)
    vid = bool(vids)
    film = ""
    if vids:
        fallback = "../" + (cover["files"][-2][1] if len(cover["files"]) > 1 else cover["files"][-1][1])
        def clip(rel, label, poster, cls=""):
            return (f'<figure class="cs-film__clip{cls}"><div class="cs-film__frame" data-reveal="clip">'
                    f'<video controls playsinline preload="metadata" poster="{"../" + poster if poster else fallback}"><source src="../{rel}" type="video/mp4">'
                    f'<a href="../{rel}">Download the video</a></video></div>'
                    f'<figcaption class="cs-film__cap mono">{esc(label)}</figcaption></figure>')
        first, rest = vids[0], vids[1:]
        film = f'<section class="cs-film" aria-label="{esc(first[1])}">' + clip(*first)
        if rest:
            film += f'<div class="cs-film__more{" cs-film__more--one" if len(rest) == 1 else ""}">' + "".join(clip(*v) for v in rest) + "</div>"
        film += "</section>"
    if p.get("behance"):
        lbl = "Watch the video on Behance ↗" if p.get("video_on_behance") and not vid else "View on Behance ↗"
        links = f'<a class="cs-behance mono" href="{esc(p["behance"])}" target="_blank" rel="noopener">{lbl}</a>'
    ar_t = f'<p class="cs-hero__ar" lang="ar" dir="rtl">{esc(p["title_ar"])}</p>' if p.get("title_ar") else ""
    slogan = (f'<blockquote class="cs-slogan" lang="ar" dir="rtl">«{esc(p["slogan_ar"])}»<cite class="mono" lang="en" dir="ltr">Brand slogan — “In the silence of history, a trace that is never forgotten.”</cite></blockquote>'
              if p.get("slogan_ar") else "")
    tagline = f'<p class="cs-tag serif" data-reveal>{esc(p["tagline"])}</p>' if p.get("tagline") else ""
    lb_data = json.dumps([{"src": "../" + media(a["ref"], pid)["files"][-1][1], "alt": a["alt"]} for a in all_imgs], ensure_ascii=False)
    jsonld = {"@context": "https://schema.org", "@type": "CreativeWork", "name": p["title"], "creator": {"@type": "Person", "name": D["name"]},
              **({"dateCreated": p["year"]} if p.get("year") else {}), "about": disc_labels(p), "image": "../" + cover["files"][-1][1]}
    nm = media(nxt["cover"], nxt["id"])
    out = head(f"{p['title']} — {p['subtitle']} | Shahaden Ali", f"{p['title']}: {p['subtitle']}. {p['intro'][:150]}",
               prefix="../", og=cover["files"][-2][1] if len(cover["files"]) > 1 else cover["files"][-1][1], jsonld=jsonld)
    out += f'<body class="case" style="--accent:{p["accent"]}">' + header("../") + f"""<main id="main">
<section class="cs-hero{' cs-hero--small' if cover['w'] < 1300 else ''}" id="top">
  <div class="cs-hero__media" style="--pos:{p.get('cover_pos', '50% 40%')};--nat:{cover['w']}px">{img(p['cover'], pid, p['title'] + ' — cover', '100vw', eager=True, prefix='../')}</div>
  <div class="cs-hero__text">
    <p class="mono cs-hero__n" data-fade>{p['number']} — {esc(disc_labels(p))}</p>
    <h1 class="cs-hero__t" data-fade>{esc(p['title'])}</h1>
    {ar_t}
    <p class="cs-hero__sub serif" data-fade>{esc(p['subtitle'])}</p>
  </div>
</section>
<section class="cs-intro">
  <div class="cs-intro__main">{tagline}<p class="cs-intro__p" data-reveal>{esc(p['intro'])}</p>{slogan}{links}</div>
  <dl class="cs-facts">{dl}</dl>
</section>
{film}
{secs}
<nav class="cs-next" aria-label="Next project" style="--accent:{nxt['accent']}">
  <a href="{nxt['id']}.html" data-cursor="Next">
    <span class="mono">Next — {nxt['number']}</span>
    <span class="cs-next__t">{esc(nxt['title'])}</span>
    <span class="cs-next__img">{img(nxt['cover'], nxt['id'], '', '(min-width: 900px) 40vw, 90vw', prefix='../')}</span>
  </a>
  <a class="mono cs-next__all" href="../index.html#index">All projects ↗</a>
</nav>
</main>
<script type="application/json" id="lb-data">{lb_data}</script>""" + footer("../")
    os.makedirs(os.path.join(SITE, "work"), exist_ok=True)
    open(os.path.join(SITE, "work", f"{pid}.html"), "w", encoding="utf-8").write(out)


if __name__ == "__main__":
    os.makedirs(MEDIA, exist_ok=True)
    order = PROJECTS
    for i, p in enumerate(order):
        build_case(p, order[(i + 1) % len(order)])
    build_index()
    os.makedirs(os.path.join(SITE, "data"), exist_ok=True)
    json.dump({"generated_from": "data/projects.json", "assets": list(MAP.values())},
              open(os.path.join(SITE, "data", "media-map.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    size = sum(os.path.getsize(f) for f in glob.glob(os.path.join(MEDIA, "*", "*.webp")))
    print(f"pages: {len(order) + 1} | source images: {len(MAP)} | webp files: {len(glob.glob(os.path.join(MEDIA, '*', '*.webp')))} | {size / 1e6:.1f} MB")

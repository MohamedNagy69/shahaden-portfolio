/* Shahaden Ali portfolio — interactions. No dependencies. */
(() => {
  const doc = document.documentElement;
  doc.classList.remove("no-js");
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fine = matchMedia("(hover: hover) and (pointer: fine)").matches;

  /* ---------- crisp images: tell srcset the real rendered width.
     Static `sizes` can't know that object-fit:cover crops (e.g. a landscape board in the tall hero arch)
     need far more pixels than the box width, so measure each image and set sizes to what it actually needs. */
  const fitSizes = () => {
    $$("img[srcset]").forEach((i) => {
      const w = i.offsetWidth, h = i.offsetHeight;
      if (w < 2 || h < 2) return;                                   // hidden (closed preview, lightbox, etc.)
      const ar = +i.getAttribute("width") / +i.getAttribute("height") || 1;
      let need = getComputedStyle(i).objectFit === "cover" ? Math.max(w, h * ar) : w;
      if (i.closest(".hero__slide")) need *= 1.12;                 // slideshow zoom
      const s = Math.ceil(need) + "px";
      if (i.sizes !== s) i.sizes = s;
    });
  };
  fitSizes();
  let fitT;
  addEventListener("resize", () => { clearTimeout(fitT); fitT = setTimeout(fitSizes, 200); });

  /* ---------- Cairo clock */
  const clock = $("[data-clock]");
  if (clock) {
    const fmt = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Africa/Cairo" });
    const tick = () => (clock.textContent = fmt.format(new Date()));
    tick(); setInterval(tick, 30000);
  }

  /* ---------- header hide on scroll down */
  const head = $("[data-head]");
  let lastY = scrollY;
  const onHead = () => {
    const y = scrollY;
    if (head) head.classList.toggle("is-hidden", y > 240 && y > lastY && !doc.classList.contains("menu-open"));
    lastY = y;
  };

  /* ---------- mobile menu */
  const btn = $("[data-menu-btn]"), menu = $("[data-menu]");
  if (btn && menu) {
    const set = (open) => {
      btn.setAttribute("aria-expanded", open);
      btn.firstElementChild.textContent = open ? "Close" : "Menu";
      doc.classList.toggle("menu-open", open);
      if (open) { menu.hidden = false; requestAnimationFrame(() => menu.classList.add("is-open")); $("a", menu)?.focus({ preventScroll: true }); }
      else { menu.classList.remove("is-open"); setTimeout(() => { if (!menu.classList.contains("is-open")) menu.hidden = true; }, reduce ? 0 : 700); }
      document.body.style.overflow = open ? "hidden" : "";
    };
    btn.addEventListener("click", () => set(btn.getAttribute("aria-expanded") !== "true"));
    $$("a", menu).forEach((a) => a.addEventListener("click", () => set(false)));
    addEventListener("keydown", (e) => { if (e.key === "Escape" && btn.getAttribute("aria-expanded") === "true") { set(false); btn.focus(); } });
  }

  /* ---------- "design build": the page assembles itself like a live design file
     (cursor swarm → sparkle anchors → wireframe placeholders / text bars → real content) */
  const bfx = (() => {
    if (reduce) return null;
    const layer = document.createElement("div");
    layer.className = "bfx"; layer.setAttribute("aria-hidden", "true");
    document.body.appendChild(layer);
    const EASE = "cubic-bezier(.65,0,.35,1)";
    const ARROW = '<svg viewBox="0 0 11 15"><path d="M.8.8v11.6l3-2.9 2 4.6 2-.9-2-4.5h4.2z" fill="#fff" stroke="#07091a" stroke-width=".9" stroke-linejoin="round"/></svg>';
    const SPARK = '<svg viewBox="0 0 12 12"><path d="M6 0C6.4 4 8 5.6 12 6 8 6.4 6.4 8 6 12 5.6 8 4 6.4 0 6 4 5.6 5.6 4 6 0z" fill="#fff"/></svg>';
    const ICO = '<svg viewBox="0 0 14 12" fill="none" stroke="#fff" stroke-width="1"><rect x=".5" y=".5" width="13" height="11" rx="1"/><path d="M1 10l4-4 3 3 2-2 3 3"/><circle cx="10" cy="3.6" r="1.1"/></svg>';
    let mark = "";
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    const add = (cls, html = "") => { const n = document.createElement("div"); n.className = cls + mark; n.innerHTML = html; layer.appendChild(n); return n; };
    const at = (n, x, y) => { n.style.transform = `translate(${x}px,${y}px)`; };
    const fadeOut = (n, ms = 400, delay = 0) => n.animate([{ opacity: 1 }, { opacity: 0 }], { duration: ms, delay, fill: "forwards" }).finished.then(() => n.remove(), () => n.remove());
    // where an element will settle once its reveal transform is gone
    const settle = (el) => {
      let x = 0, y = 0;
      for (let n = el; n && n !== document.body; n = n.parentElement) {
        if (!n.matches("[data-reveal], [data-fade]")) continue;
        const tf = getComputedStyle(n).transform;
        if (tf && tf !== "none") { const m = new DOMMatrixReadOnly(tf); x += m.m41; y += m.m42; }
      }
      return { m41: x, m42: y };
    };
    const box = (el) => { const r = el.getBoundingClientRect(), m = settle(el); return { x: r.left + scrollX - m.m41, y: r.top + scrollY - m.m42, w: r.width, h: r.height }; };

    const cursor = (x, y) => { const c = add("bfx__cur", ARROW); c.x = x; c.y = y; at(c, x, y); return c; };
    const glide = (c, x, y, ms, easing = EASE) => {
      const a = c.animate([{ transform: `translate(${c.x}px,${c.y}px)` }, { transform: `translate(${x}px,${y}px)` }], { duration: ms, easing, fill: "forwards" });
      c.x = x; c.y = y;
      return a.finished.then(() => { if (c.isConnected) { at(c, x, y); a.cancel(); } }, () => {});
    };
    const spark = (x, y, delay = 0, life = 900) => {
      const s = add("bfx__spark", SPARK); s.style.opacity = 0;
      const t = (sc, rot) => `translate(${x}px,${y}px) scale(${sc}) rotate(${rot}deg)`;
      s.animate([{ opacity: 0, transform: t(0, 0) }, { opacity: 1, transform: t(1.15, 45), offset: .35 }, { opacity: .8, transform: t(.8, 90), offset: .7 }, { opacity: 0, transform: t(0, 135) }],
        { duration: life, delay, easing: "ease-out", fill: "forwards" }).finished.then(() => s.remove(), () => s.remove());
    };
    // white wireframe placeholder growing from its top-left corner, node dots, image glyph, blue size pill
    const frame = async (r, { pill = false, icon = false, grow = 420 } = {}) => {
      const f = add("bfx__frame" + (pill ? " bfx__frame--pill" : ""), pill ? "" :
        '<i class="bfx__n"></i><i class="bfx__n"></i><i class="bfx__n"></i><i class="bfx__n"></i>' +
        (icon ? `<span class="bfx__ico">${ICO}</span>` : "") + `<span class="bfx__pill">${Math.round(r.w)} × ${Math.round(r.h)}</span>`);
      at(f, r.x, r.y);
      const g = f.animate([{ width: "0px", height: "0px" }, { width: r.w + "px", height: r.h + "px" }], { duration: grow, easing: EASE, fill: "forwards" });
      spark(r.x, r.y); spark(r.x + r.w, r.y + r.h, grow * .7);
      await g.finished.catch(() => {});
      const p = f.querySelector(".bfx__pill"); if (p) p.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 180, fill: "forwards" });
      return f;
    };
    // one placeholder bar per rendered line of text
    const lines = (el) => {
      const rg = document.createRange(); rg.selectNodeContents(el);
      const m = settle(el), out = [];
      [...rg.getClientRects()].forEach((q) => {
        if (q.width < 6 || q.height < 4) return;
        const x = q.left + scrollX - m.m41, y = q.top + scrollY - m.m42;
        const L = out.find((o) => Math.abs(o.y - y) < q.height * .5);
        if (L) { const right = Math.max(L.x + L.w, x + q.width); L.x = Math.min(L.x, x); L.w = right - L.x; L.h = Math.max(L.h, q.height); }
        else out.push({ x, y, w: q.width, h: q.height });
      });
      return out.slice(0, 14);
    };
    const bars = async (el, { step = 55, grow = 360 } = {}) => {
      const ls = lines(el);
      const ns = ls.map((l, k) => {
        const b = add("bfx__bar"), y = l.y + l.h * .18;
        b.style.width = l.w + "px"; b.style.height = l.h * .64 + "px"; at(b, l.x, y);
        b.animate([{ transform: `translate(${l.x}px,${y}px) scaleX(0)` }, { transform: `translate(${l.x}px,${y}px) scaleX(1)` }], { duration: grow, delay: k * step, easing: EASE, fill: "backwards" });
        return b;
      });
      if (ls[0]) spark(ls[0].x, ls[0].y);
      await wait(grow + Math.max(0, ls.length - 1) * step);
      return ns;
    };
    // blue "picked layer" box
    const select = (r, ms = 520) => {
      const s = add("bfx__sel", "<i></i><i></i><i></i><i></i>");
      at(s, r.x - 4, r.y - 4); s.style.width = r.w + 8 + "px"; s.style.height = r.h + 8 + "px";
      s.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 120 }); fadeOut(s, 250, ms);
    };
    // small cursors drifting around an area, a few hops each, then gone
    let alive = 0;
    const drifters = (a, n, life = 2200) => {
      for (let k = 0; k < n && alive < 10; k++) {
        alive++;
        const c = cursor(a.x + Math.random() * a.w, a.y + Math.random() * a.h); c.style.opacity = 0;
        (async () => {
          await wait(k * 90);
          c.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 250, fill: "forwards" });
          const hops = 1 + ((Math.random() * 2) | 0);
          for (let h = 0; h < hops; h++) { await glide(c, c.x + (Math.random() - .5) * 170, c.y + (Math.random() - .5) * 90, (life / hops) * .75); await wait((life / hops) * .25); }
          await fadeOut(c, 300); alive--;
        })();
      }
    };
    // a tight flock of cursors circling the centre, then collapsing to a point
    const swarm = async (cx, cy, n = 12) => {
      const cs = Array.from({ length: n }, () => cursor(cx + (Math.random() - .5) * 90, cy + (Math.random() - .5) * 50));
      cs.forEach((c) => c.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200 }));
      for (let k = 0; k < 3; k++) await Promise.all(cs.map(() => 0).map((_, j) => { const a = Math.random() * Math.PI * 2, rr = 18 + Math.random() * 42; return glide(cs[j], cx + Math.cos(a) * rr * 1.6, cy + Math.sin(a) * rr * .8, 250, "ease-in-out"); }));
      cs.forEach((c) => fadeOut(c, 260));
      await Promise.all(cs.map((c) => glide(c, cx, cy, 260, "cubic-bezier(.5,0,.75,0)")));
    };
    // build one unit: media -> wireframe, buttons/links -> blue pick, text -> line bars; then it appears
    const show = (el) => { if (el.classList.contains("bfx-in")) return; el.classList.add("bfx-in"); el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 500, easing: "ease-out" }); };
    const build = async (el) => {
      const kind = el.matches("img,video") ? "media" : el.matches("button,a") ? "ctl" : "text";
      const tgt = kind === "media" ? (el.closest('[data-reveal="clip"]') || (el.parentElement.tagName === "PICTURE" ? el.parentElement : el)) : el;
      const r = box(tgt);
      if (r.w < 8 || r.h < 6) { show(el); return; }
      if (kind === "media" || Math.random() < .45) drifters({ x: r.x - 40, y: r.y - 30, w: r.w + 80, h: Math.min(r.h, innerHeight * .6) + 60 }, kind === "media" ? 2 : 1, 1700);
      if (kind === "media") {
        if (r.w < 40 || r.h < 40) { show(el); return; }
        const f = await frame(r, { icon: true, grow: 400 }); show(el); await wait(350); fadeOut(f, 420);
      } else if (kind === "ctl") {
        select(r, 560); spark(r.x + r.w, r.y); await wait(150); show(el);
      } else {
        const ns = await bars(el, { step: 45, grow: 320 }); show(el); await wait(200); ns.forEach((b, k) => fadeOut(b, 360, k * 25));
      }
    };
    return { layer, box, frame, bars, spark, select, drifters, swarm, fadeOut, wait, build, setMark: (m) => { mark = m ? " " + m : ""; } };
  })();

  /* header: a dark pill placeholder, then each item is picked and dropped in (every page) */
  const goEl = (el) => el && el.classList.add("bfx-go");
  const siteHead = $(".site-head");
  const headBits = siteHead ? $$(".brand, .site-nav a, .site-status, .menu-btn", siteHead).filter((e) => e.getClientRects().length) : [];
  const buildHead = async (stop = () => false) => {
    if (!bfx || !headBits.length) { headBits.forEach(goEl); return; }
    const B = bfx, rs = headBits.map((e) => B.box(e)), x0 = Math.min(...rs.map((r) => r.x)) - 14, y0 = Math.min(...rs.map((r) => r.y)) - 8;
    const r = { x: x0, y: y0, w: Math.max(...rs.map((r) => r.x + r.w)) + 14 - x0, h: Math.max(...rs.map((r) => r.y + r.h)) + 8 - y0 };
    const pill = await B.frame(r, { pill: true, grow: 380 });
    for (let k = 0; k < headBits.length && !stop(); k++) { B.select(rs[k]); goEl(headBits[k]); await B.wait(95); }
    headBits.forEach(goEl);
    await B.wait(350); B.fadeOut(pill, 400);
  };

  /* home intro: built the same way, element by element, with the header bar assembling at the top */
  const heroEl = $(".hero");
  if (heroEl && bfx && doc.classList.contains("bfx-hold")) {
    const B = bfx, q = (s) => $(s, heroEl);
    const name = q(".hero__name"), go = (el) => el && el.classList.add("bfx-go");
    const parts = [[q(".hero__kicker"), "text"], [name, "name"], [q(".hero__archwrap"), "img"], [q(".hero__statement"), "text"], [q(".hero__disc"), "text"], [q(".hero__scroll"), "text"]].filter(([el]) => el);
    const evs = ["pointerdown", "keydown", "wheel", "touchstart"];
    let done = false;
    const finish = () => {
      if (done) return; done = true;
      [...parts.map(([el]) => el), ...headBits, ...$$("[data-fade]", heroEl)].forEach(go);
      name && name.classList.remove("bfx-wire");
      $$(".is-intro", B.layer).forEach((n) => B.fadeOut(n, 250));
      B.setMark("");
      evs.forEach((t) => removeEventListener(t, finish));
    };
    evs.forEach((t) => addEventListener(t, finish, { passive: true }));
    name && name.classList.add("bfx-wire");
    B.setMark("is-intro");
    (async () => {
      const vw = innerWidth, vh = innerHeight, sx = scrollX, sy = scrollY;
      await B.swarm(sx + vw * .5, sy + vh * .42, 12);
      if (done) return;
      for (let k = 0; k < 14; k++) B.spark(sx + vw * (.06 + Math.random() * .88), sy + vh * (.1 + Math.random() * .8), k * 28, 700);
      B.drifters({ x: sx + vw * .05, y: sy + vh * .15, w: vw * .9, h: vh * .75 }, 7, 2600);
      await B.wait(160);
      const jobs = [];
      jobs.push(buildHead(() => done));
      parts.forEach(([el, kind], j) => jobs.push(B.wait(120 + j * 110).then(async () => {
        if (done) return;
        if (kind === "text") { const ns = await B.bars(el, { step: 45, grow: 320 }); go(el); await B.wait(200); ns.forEach((b, k) => B.fadeOut(b, 350, k * 25)); return; }
        const f = await B.frame(B.box(el), { icon: kind === "img", grow: 460 });
        go(el);
        if (kind === "name") B.wait(950).then(() => name.classList.remove("bfx-wire"));
        await B.wait(kind === "name" ? 750 : 450); B.fadeOut(f, 450);
      })));
      await Promise.all(jobs);
      await B.wait(500);
      finish();
    })();
  } else {
    if (heroEl) $$(".hero > *", heroEl).forEach(goEl);
    if (bfx && doc.classList.contains("bfx-hold")) buildHead(); else headBits.forEach(goEl);
  }

  /* every other block on the page (main + footer) is a build unit: hidden until it scrolls in, then built */
  if (bfx) {
    const SKIP = ".hero, .ticker, .menu, [data-lightbox], .bfx, .site-head, .skip, .cursor";
    const ANY = "h1,h2,h3,h4,h5,p,li,dt,dd,figcaption,blockquote,button,a.btn,a.feature__link,a.contact__mail,img,video";
    const cands = $$("main, footer").flatMap((s) => $$(ANY, s)).filter((e) => !e.closest(SKIP));
    const pool = new Set(cands);
    // media always; text only at the innermost level so nothing is built twice
    const units = cands.filter((e) => e.matches("img,video") || !$$(ANY, e).some((d) => pool.has(d)));
    doc.classList.add("bfx-on");
    // units inside a clipped reveal are watched through their container (the clip hides them from the observer)
    const watch = new Map();
    units.forEach((u) => {
      u.classList.add("bfx-u");
      const t = u.closest('[data-reveal="clip"]') || u;
      watch.has(t) ? watch.get(t).push(u) : watch.set(t, [u]);
    });
    let k = 0;
    const uio = new IntersectionObserver((es) => {
      k = 0;
      es.filter((e) => e.isIntersecting).forEach((e) => {
        uio.unobserve(e.target);
        watch.get(e.target).forEach((u) => setTimeout(() => bfx.build(u), k++ * 70));
      });
    }, { rootMargin: "0px", threshold: 0 });
    watch.forEach((_, t) => uio.observe(t));
  }

  /* ---------- scroll reveals */
  const reveal = (el) => el.classList.add("is-in");
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      const el = e.target, d = 0;
      setTimeout(() => reveal(el), d);
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
  $$("[data-reveal]").forEach((el) => {
    // stagger siblings inside the same parent
    const sibs = $$(":scope > [data-reveal]", el.parentElement);
    el.style.setProperty("--d", `${Math.min(sibs.indexOf(el), 6) * 70}ms`);
    reduce ? el.classList.add("is-in") : io.observe(el);
  });

  /* ---------- hero: arch slideshow + pointer parallax */
  const arch = $("[data-arch]");
  if (arch) {
    const slides = $$(".hero__slide", arch), cap = $("[data-hero-cap]");
    let i = 0, timer = null, visible = true;
    const show = (n) => {
      slides[i].classList.remove("is-on"); slides[i].tabIndex = -1;
      i = (n + slides.length) % slides.length;
      slides[i].classList.add("is-on"); slides[i].tabIndex = 0;
      if (cap) cap.textContent = slides[i].dataset.caption;
    };
    const play = () => { if (!reduce && !timer && visible && !document.hidden) timer = setInterval(() => show(i + 1), 3600); };
    const stop = () => { clearInterval(timer); timer = null; };
    new IntersectionObserver(([e]) => { visible = e.isIntersecting; visible ? play() : stop(); }).observe(arch);
    document.addEventListener("visibilitychange", () => (document.hidden ? stop() : play()));
    arch.addEventListener("mouseenter", stop); arch.addEventListener("mouseleave", play);
    arch.addEventListener("focusin", stop);
    if (fine && !reduce) {
      const hero = arch.closest(".hero");
      hero.addEventListener("pointermove", (e) => {
        const r = hero.getBoundingClientRect();
        arch.style.setProperty("--px", `${((e.clientX - r.left) / r.width - 0.5) * 34}px`);
        arch.style.setProperty("--py", `${((e.clientY - r.top) / r.height - 0.5) * 24}px`);
      });
    }
    play();
  }

  /* ---------- discipline links in hero preselect a filter */
  $$("[data-filter-link]").forEach((a) => a.addEventListener("click", () => {
    const chip = $(`[data-filter="${a.dataset.filterLink}"]`); chip && chip.click();
  }));

  /* ---------- index filter */
  const list = $("[data-index-list]");
  if (list) {
    const chips = $$("[data-filter]"), rows = $$(".row", list), empty = $("[data-empty]");
    const apply = (id, push = true) => {
      chips.forEach((c) => c.setAttribute("aria-pressed", String(c.dataset.filter === id)));
      let n = 0;
      rows.forEach((r) => { const on = id === "all" || r.dataset.disc.split(" ").includes(id); r.classList.toggle("is-hidden", !on); if (on) n++; });
      $$("[data-blurb]").forEach((b) => (b.hidden = b.dataset.blurb !== id));
      if (empty) empty.hidden = n > 0;
      if (push) { const u = new URL(location); id === "all" ? u.searchParams.delete("d") : u.searchParams.set("d", id); history.replaceState(null, "", u); }
      if (!reduce) rows.filter((r) => !r.classList.contains("is-hidden")).forEach((r, k) => r.animate([{ opacity: 0, transform: "translateY(10px)" }, { opacity: 1, transform: "none" }], { duration: 500, delay: k * 40, easing: "cubic-bezier(.16,1,.3,1)", fill: "backwards" }));
    };
    chips.forEach((c) => c.addEventListener("click", () => apply(c.dataset.filter)));
    const d = new URL(location).searchParams.get("d");
    if (d && chips.some((c) => c.dataset.filter === d)) apply(d, false);

    // floating preview that follows the pointer
    const box = $("[data-preview-box]");
    if (box && fine) {
      const pimg = $("img", box);
      let x = 0, y = 0, tx = 0, ty = 0, raf = 0, vx = 0;
      const loop = () => {
        const nx = x + (tx - x) * 0.18; vx = nx - x; x = nx; y += (ty - y) * 0.18;
        box.style.setProperty("--x", `${x + 24}px`); box.style.setProperty("--y", `${y - 110}px`); box.style.setProperty("--r", `${Math.max(-8, Math.min(8, vx * 0.6))}deg`);
        raf = Math.abs(tx - x) + Math.abs(ty - y) > 0.5 ? requestAnimationFrame(loop) : 0;
      };
      list.addEventListener("pointermove", (e) => { tx = e.clientX; ty = e.clientY; if (!raf) raf = requestAnimationFrame(loop); });
      $$("a[data-preview]", list).forEach((a) => {
        a.addEventListener("pointerenter", (e) => { pimg.src = a.dataset.preview; if (!box.classList.contains("is-on")) { x = tx = e.clientX; y = ty = e.clientY; } box.classList.add("is-on"); });
        a.addEventListener("pointerleave", () => box.classList.remove("is-on"));
      });
    }
  }

  /* ---------- scroll-linked: ticker, feature depth, process track */
  const ticker = $("[data-ticker]");
  const depths = $$("[data-depth]");
  const proc = $("[data-process]"), track = $("[data-process-track]"), bar = $("[data-process-bar]");
  const wide = matchMedia("(min-width: 1024px)");
  const setupProcess = () => {
    if (!proc || !track) return;
    const on = wide.matches && !reduce;
    proc.classList.toggle("is-h", on);
    track.style.removeProperty("--tx");
    if (on) proc.style.setProperty("--ph-h", `${track.scrollWidth - innerWidth + innerHeight * 1.15}px`);
  };
  setupProcess(); wide.addEventListener("change", setupProcess); addEventListener("resize", setupProcess);
  addEventListener("load", setupProcess);

  let ticking = false;
  const frame = () => {
    ticking = false;
    onHead();
    if (reduce) return;
    const vh = innerHeight;
    if (ticker) {
      const r = ticker.getBoundingClientRect();
      if (r.bottom > 0 && r.top < vh) ticker.style.setProperty("--tx", `${-(scrollY * 0.35) % (ticker.scrollWidth / 3)}px`);
    }
    if (fine) depths.forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.bottom > 0 && r.top < vh) el.style.setProperty("--dy", `${(r.top + r.height / 2 - vh / 2) * parseFloat(el.dataset.depth)}px`);
    });
    if (proc && proc.classList.contains("is-h")) {
      const r = proc.getBoundingClientRect();
      const total = proc.offsetHeight - vh;
      const p = Math.min(1, Math.max(0, -r.top / total));
      track.style.setProperty("--tx", `${-p * (track.scrollWidth - innerWidth + innerWidth * 0.1)}px`);
      bar && bar.parentElement.style.setProperty("--p", p.toFixed(4));
    }
  };
  addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(frame); } }, { passive: true });
  frame();

  /* ---------- custom cursor */
  const cur = $(".cursor");
  if (cur && fine && !reduce) {
    const label = $(".cursor__label", cur);
    let cx = -100, cy = -100, mx = -100, my = -100, craf = 0;
    const move = () => { cx += (mx - cx) * 0.25; cy += (my - cy) * 0.25; cur.style.transform = `translate3d(${cx}px, ${cy}px, 0)`; craf = Math.abs(mx - cx) + Math.abs(my - cy) > 0.3 ? requestAnimationFrame(move) : 0; };
    addEventListener("pointermove", (e) => { mx = e.clientX; my = e.clientY; doc.classList.add("has-cursor"); if (!craf) craf = requestAnimationFrame(move); }, { passive: true });
    document.addEventListener("pointerleave", () => doc.classList.remove("has-cursor"));
    document.addEventListener("pointerover", (e) => {
      const t = e.target.closest("[data-cursor], .g-open");
      if (t) { label.textContent = t.dataset.cursor || "Enlarge"; cur.classList.add("is-label"); } else cur.classList.remove("is-label");
    });
  }

  /* ---------- lightbox (case pages) */
  const lb = $("[data-lightbox]"), lbData = $("#lb-data");
  if (lb && lbData) {
    const items = JSON.parse(lbData.textContent);
    const im = $("[data-lb-img]", lb), capEl = $("[data-lb-cap]", lb);
    let k = 0, opener = null;
    const show = (n) => { k = (n + items.length) % items.length; im.src = items[k].src; im.alt = items[k].alt; capEl.textContent = `${k + 1} / ${items.length} — ${items[k].alt}`; };
    $$("[data-lb]").forEach((b) => b.addEventListener("click", () => { opener = b; show(+b.dataset.lb); lb.showModal(); document.body.style.overflow = "hidden"; }));
    lb.addEventListener("close", () => { document.body.style.overflow = ""; opener && opener.focus(); });
    $("[data-lb-close]", lb).addEventListener("click", () => lb.close());
    $("[data-lb-prev]", lb).addEventListener("click", () => show(k - 1));
    $("[data-lb-next]", lb).addEventListener("click", () => show(k + 1));
    lb.addEventListener("click", (e) => { if (e.target === lb || e.target.tagName === "FIGURE") lb.close(); });
    lb.addEventListener("keydown", (e) => { if (e.key === "ArrowRight") show(k + 1); if (e.key === "ArrowLeft") show(k - 1); });
    let sx = null;
    lb.addEventListener("touchstart", (e) => (sx = e.touches[0].clientX), { passive: true });
    lb.addEventListener("touchend", (e) => { if (sx === null) return; const dx = e.changedTouches[0].clientX - sx; if (Math.abs(dx) > 50) show(k + (dx < 0 ? 1 : -1)); sx = null; });
  }

  /* ---------- back to top */
  $$("[data-top]").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" }); }));
})();

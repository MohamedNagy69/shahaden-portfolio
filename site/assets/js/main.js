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

  /* ---------- scroll reveals */
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); } });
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

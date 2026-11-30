/* BolKamai motion layer. Pure decoration: if this file fails to load, the app still works.
   No libraries. Everything respects prefers-reduced-motion. */
(() => {
  'use strict';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));

  // ---- 1. scroll progress line + floating mic button -------------------------------------------
  const prog = $('#progress'); const fab = $('#fab'); const mic = $('#mic');
  let ticking = false;
  function onScroll() {
    if (ticking) return; ticking = true;
    requestAnimationFrame(() => {
      const max = document.documentElement.scrollHeight - innerHeight;
      if (prog) prog.style.setProperty('--p', max > 0 ? Math.min(1, scrollY / max).toFixed(4) : '0');
      ticking = false;
    });
  }
  addEventListener('scroll', onScroll, { passive: true }); onScroll();

  if (fab && mic && 'IntersectionObserver' in window) {
    let hideTimer = 0;
    new IntersectionObserver(([e]) => {
      clearTimeout(hideTimer);
      if (!e.isIntersecting) { fab.hidden = false; requestAnimationFrame(() => fab.classList.add('show')); }
      else { fab.classList.remove('show'); hideTimer = setTimeout(() => { fab.hidden = true; }, 450); }
    }, { threshold: 0 }).observe(mic);
    fab.addEventListener('click', () => {
      scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
      setTimeout(() => mic.click(), reduce ? 0 : 380); // still inside the tap's activation window
    });
  }

  // ---- 2. staged reveal of the cards -----------------------------------------------------------
  if (!reduce && 'IntersectionObserver' in window) {
    const cards = $$('main > .card:not(#pending):not(#answer):not(#heard)');
    cards.forEach((c, i) => { c.classList.add('rv'); c.style.setProperty('--d', Math.min(i, 4) * 70 + 'ms'); });
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      const c = e.target; c.classList.add('in'); io.unobserve(c);
      setTimeout(() => { c.classList.remove('rv', 'in'); c.style.removeProperty('--d'); }, 1200);
    }), { threshold: 0.06, rootMargin: '0px 0px -5% 0px' });
    cards.forEach((c) => io.observe(c));
    setTimeout(() => cards.forEach((c) => { if (c.classList.contains('rv') && !c.classList.contains('in')) c.classList.add('in'); }), 2500); // safety net
  }

  // ---- 3. cursor spotlight on cards, ripple on buttons -----------------------------------------
  document.addEventListener('pointermove', (e) => {
    const c = e.target.closest && e.target.closest('.card'); if (!c) return;
    const r = c.getBoundingClientRect();
    c.style.setProperty('--mx', (e.clientX - r.left) + 'px'); c.style.setProperty('--my', (e.clientY - r.top) + 'px');
  }, { passive: true });
  document.addEventListener('pointerdown', (e) => {
    const b = e.target.closest && e.target.closest('.btn,.chip,.tab'); if (!b || reduce || b.disabled) return;
    const r = b.getBoundingClientRect(); const d = Math.max(r.width, r.height) * 2;
    const s = document.createElement('span'); s.className = 'rip';
    s.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`;
    b.appendChild(s); setTimeout(() => s.remove(), 700);
  });

  // ---- 4. numbers count up whenever app.js writes a new value ----------------------------------
  const nf = new Intl.NumberFormat('en-IN');
  const parts = (str) => {
    const m = /^(\D*?)(-?[\d,]+(?:\.\d+)?)(.*)$/.exec(str || '');
    return m ? { pre: m[1], num: parseFloat(m[2].replace(/,/g, '')), post: m[3] } : null;
  };
  function countTo(el, text) {
    const to = parts(text);
    if (!to) { el.__cur = null; return; }
    const from = el.__cur == null ? 0 : el.__cur;
    if (reduce || from === to.num) { el.__cur = to.num; return; }
    cancelAnimationFrame(el.__raf);
    const t0 = performance.now(); const dur = Math.min(1100, 500 + Math.abs(to.num - from) * 0.6);
    const step = (now) => {
      const k = Math.min(1, (now - t0) / dur); const ease = 1 - Math.pow(1 - k, 4);
      const v = from + (to.num - from) * ease;
      const out = k >= 1 ? text : to.pre + nf.format(Math.round(v)) + to.post;
      el.__written = out; el.textContent = out; el.__cur = k >= 1 ? to.num : v;
      if (k < 1) el.__raf = requestAnimationFrame(step);
      else if (el.id === 'kNet') { el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump'); }
    };
    el.__raf = requestAnimationFrame(step);
  }
  const mo = new MutationObserver((recs) => {
    const seen = new Set();
    recs.forEach((r) => {
      const el = r.target.nodeType === 1 ? r.target : r.target.parentElement;
      if (!el || seen.has(el)) return; seen.add(el);
      const txt = el.textContent;
      if (txt === el.__written) return; // our own write
      countTo(el, txt);
    });
  });
  ['#kNet', '#kGross', '#kCost', '#kHourly', '#kOrders', '#kWait'].forEach((sel) => {
    const el = $(sel); if (el) mo.observe(el, { childList: true, characterData: true, subtree: true });
  });

  // ---- 5. coins and confetti -------------------------------------------------------------------
  const cv = $('#fx'); const ctx = cv && cv.getContext ? cv.getContext('2d') : null;
  let bits = []; let raf = 0; let W = 0; let H = 0;
  function size() {
    const dpr = Math.min(2, devicePixelRatio || 1); W = innerWidth; H = innerHeight;
    cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  const COLORS = ['#FFD166', '#FFB627', '#8FA5FF', '#6D4AFF', '#C9B8FF', '#34D399'];
  function burst(x, y, n) {
    for (let i = 0; i < n; i++) {
      const a = -Math.PI / 2 + (Math.random() - 0.5) * 2.2; const sp = 6 + Math.random() * 10;
      bits.push({ x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, g: 0.32 + Math.random() * 0.12, r: Math.random() * 6.28, vr: (Math.random() - 0.5) * 0.4,
        life: 70 + Math.random() * 50, coin: Math.random() < 0.38, c: COLORS[(Math.random() * COLORS.length) | 0], s: 6 + Math.random() * 7 });
    }
  }
  function frame() {
    ctx.clearRect(0, 0, W, H);
    bits = bits.filter((b) => b.life > 0 && b.y < H + 40);
    for (const b of bits) {
      b.vx *= 0.992; b.vy += b.g; b.x += b.vx; b.y += b.vy; b.r += b.vr; b.life -= 1;
      ctx.save(); ctx.globalAlpha = Math.min(1, b.life / 28); ctx.translate(b.x, b.y); ctx.rotate(b.r);
      if (b.coin) {
        const sx = Math.abs(Math.cos(b.r * 1.7)) * 0.85 + 0.15; ctx.scale(sx, 1);
        const g = ctx.createRadialGradient(-3, -3, 1, 0, 0, 12); g.addColorStop(0, '#FFF1B8'); g.addColorStop(1, '#FFB627');
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, 11, 0, 6.283); ctx.fill();
        ctx.fillStyle = '#7A4B00'; ctx.font = '800 13px Bricolage, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('₹', 0, 1);
      } else { ctx.fillStyle = b.c; ctx.fillRect(-b.s / 2, -b.s / 4, b.s, b.s / 2); }
      ctx.restore();
    }
    if (bits.length) raf = requestAnimationFrame(frame); else { raf = 0; ctx.clearRect(0, 0, W, H); }
  }
  function celebrate(big) {
    if (reduce || !ctx) return;
    size();
    const btn = $('#cOk'); const r = (btn || mic || document.body).getBoundingClientRect();
    burst(r.left + r.width / 2, Math.min(H - 40, r.top + r.height / 2), big ? 110 : 60);
    if (!raf) raf = requestAnimationFrame(frame);
  }
  window.FX = { celebrate };
  addEventListener('resize', () => { if (ctx && bits.length) size(); });

  // when today's target is reached, celebrate once (not on first page load)
  const tBar = $('#tBar');
  if (tBar) {
    const born = performance.now(); let was = false;
    new MutationObserver(() => {
      const done = tBar.classList.contains('done');
      if (!was && done && performance.now() - born > 3500) celebrate(true); // not on first load
      was = done;
    }).observe(tBar, { attributes: true, attributeFilter: ['class'] });
  }
})();

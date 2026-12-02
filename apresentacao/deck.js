(() => {
  const { animate, stagger } = Motion;
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const W = 1920, H = 1080;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const stage = $('#stage');
  const slides = $$('.slide');
  const N = slides.length;

  /* ---------- dados do modelo (equacoes.js) ---------- */
  const M = window.MODELO || { contagens: {}, equacoes: {} };
  $$('[data-n]').forEach(e => { e.textContent = M.contagens[e.dataset.n] ?? '?'; });

  // tabela de alocacao (slide 8) e comandos esperados dos cenarios (slide 13): vem do modelo e de scenarios.json
  (M.alocacoes || []).forEach(a => {
    const tr = document.createElement('tr');
    tr.dataset.step = 1;
    tr.innerHTML = `<td><code>${a.atividade}</code></td><td>&rarr;</td><td><code>${a.controlador}</code></td><td>em</td><td><code>${a.modulo}</code></td>`;
    $('#aloc').append(tr);
  });
  $$('[data-cen]').forEach(tr => {
    const c = (M.cenarios || []).find(x => x.id === tr.dataset.cen);
    $('.esp', tr).textContent = c ? `${c.entrada} / ${c.saida}${tr.dataset.mult ? ' ' + tr.dataset.mult : ''}` : '?';
  });

  // quebra a equacao so em operadores logicos/aritmeticos; o texto e o do modelo
  function formatEq(eq, ops) {
    const parts = eq.split(new RegExp('( ' + ops.map(o => o.replace(/[|?*+]/g, '\\$&')).join(' | ') + ' )'));
    let out = '', depth = 0;
    for (let i = 0; i < parts.length; i++) {
      const p = parts[i];
      if (i % 2 === 1) { out += '\n' + '  '.repeat(Math.max(depth, 0)) + p.trim() + ' '; continue; }
      out += p;
      depth += (p.match(/\(/g) || []).length - (p.match(/\)/g) || []).length;
    }
    return out;
  }
  $$('code[data-eq]').forEach(c => {
    let eq = M.equacoes[c.dataset.eq] || '?';
    if (c.dataset.clause) eq = eq.split(' && ').find(t => t.includes(c.dataset.clause)) || eq;
    const ops = (c.dataset.split || '&&,||,?,:').split(',');
    c.textContent = formatEq(eq, ops);
  });

  /* ---------- escala 16:9 ---------- */
  function fit() {
    const s = Math.min(innerWidth / W, innerHeight / H);
    stage.style.transform = `scale(${s}) translate(-50%,-50%)`;
  }
  addEventListener('resize', fit); fit();

  /* ---------- animacao ---------- */
  const last = v => Array.isArray(v) ? v[v.length - 1] : v;
  function fx(els, kf, opts = {}) {
    els = [].concat(els);
    if (!els.length) return;
    if (RM) { els.forEach(e => { if ('opacity' in kf) e.style.opacity = last(kf.opacity); }); return; }
    animate(els, kf, { duration: .5, ease: [.2, .8, .2, 1], ...opts });
  }
  const set = (els, o) => [].concat(els).forEach(e => Object.assign(e.style, o));

  let idx = -1, step = 0;
  const maxStep = i => +slides[i].dataset.steps || 0;
  const stepEls = s => $$('[data-step],[data-hide-at]', s);
  const wanted = (e, st) =>
    (e.dataset.step === undefined || st >= +e.dataset.step) &&
    (e.dataset.hideAt === undefined || st < +e.dataset.hideAt);

  function paintStates(s, st, instant) {
    $$('[data-on]', s).forEach(e => {
      const [a, b] = e.dataset.on.split('-').map(Number);
      e.classList.toggle('on', st >= a && st <= b);
    });
    $$('[data-xs]', s).forEach(e => {
      const xs = e.dataset.xs.split(',').map(Number);
      const x = xs[Math.min(st, xs.length - 1)];
      if (instant || RM) e.style.transform = `translateX(${x}px)`;
      else animate(e, { x }, { duration: .8, ease: [.3, .9, .3, 1] });
    });
  }

  // aplica o estado do passo; so anima o que mudou
  function apply(s, st, instant) {
    const els = stepEls(s), appearing = [];
    els.forEach(e => {
      const want = wanted(e, st);
      e.classList.toggle('cur', e.dataset.step !== undefined && +e.dataset.step === st);
      if (e._on === want) return;
      e._on = want;
      e.style.pointerEvents = want ? '' : 'none'; // camadas escondidas nao capturam clique (zoom)
      const grow = e.dataset.grow === 'x';
      if (instant || RM) { e.style.opacity = want ? 1 : 0; if (grow) e.style.transform = `scaleX(${want ? 1 : 0})`; return; }
      if (want) appearing.push(e);
      else { fx(e, { opacity: 0 }, { duration: .18 }); if (grow) set(e, { transform: 'scaleX(0)' }); }
    });
    // blocos que entram juntos (mesmo passo) entram em cascata
    appearing.forEach((e, i) => {
      if (e.dataset.grow === 'x') { e.style.opacity = 1; animate(e, { scaleX: [0, 1] }, { duration: .9, ease: [.4, 0, .2, 1] }); return; }
      const kf = { opacity: [0, 1] };
      if (e.tagName.toLowerCase() === 'rect' || e.tagName.toLowerCase() === 'circle') kf.scale = [1.06, 1];
      else if (!['g', 'line', 'path'].includes(e.tagName.toLowerCase()) && !e.classList.contains('layer')) kf.x = [-24, 0];
      animate(e, kf, { duration: .5, delay: stagger(.1)(i, appearing.length), ease: [.2, .8, .2, 1] });
    });
    paintStates(s, st, instant);
  }

  function enter(i, st, back) {
    const s = slides[i];
    s.classList.add('active');
    document.body.classList.toggle('on-dark', s.classList.contains('dark'));
    const risers = $$('.rise,.pop', s);
    stepEls(s).forEach(e => { e._on = undefined; if (e.dataset.step !== undefined) e.style.opacity = 0; else e.style.opacity = 1; });
    const instant = back || st > 0;
    if (instant || RM) {
      risers.forEach(e => { e.style.opacity = 1; });
      apply(s, st, true);
    } else {
      risers.forEach(e => { e.style.opacity = 0; });
      apply(s, 0, true);
      fx($('h2', s) || [], { opacity: [0, 1] }, { duration: .4 });
      const ease = [.2, .8, .2, 1];
      const go = (els, kf, o) => els.length && animate(els, kf, o);
      go(risers.filter(e => !e.classList.contains('pop')), { opacity: [0, 1], x: [-20, 0] }, { duration: .55, delay: stagger(.11, { startDelay: .15 }), ease });
      go(risers.filter(e => e.classList.contains('pop')), { opacity: [0, 1], scale: [.97, 1] }, { duration: .6, delay: .25, ease });
      if (i === 0) coverIntro(s);
    }
    if (i === 0 && (instant || RM)) $$('.bay-lines path', s).forEach(p => p.style.strokeDashoffset = 0);
  }

  function coverIntro(s) {
    const lines = $$('.bay-lines path', s);
    set(lines, { strokeDashoffset: 1 });
    lines.forEach((l, i) => animate(1, 0, { duration: 1.1, delay: i * .12, ease: [.4, 0, .2, 1], onUpdate: v => { l.style.strokeDashoffset = v; } }));
    animate($('.ticket', s), { y: [-260, 0], opacity: [0, 1] }, { duration: .9, delay: 1.4, ease: [.2, 1.1, .3, 1] });
  }

  function leave(i) {
    const s = slides[i];
    if (!s) return;
    s.classList.remove('active');
    $$('*', s).forEach(e => { e.getAnimations && e.getAnimations().forEach(a => a.finish()); });
  }

  function hud() {
    $('#hud-n').textContent = `${idx + 1} / ${N}`;
    const m = maxStep(idx);
    const p = Math.min(1, (idx + (m ? step / (m + 1) : 0)) / (N - 1));
    $('#hud-bar i').style.width = (p * 100) + '%';
    try { history.replaceState(null, '', '#' + (idx + 1) + (step ? '/' + step : '')); } catch (e) { /* file:// restrito */ }
  }

  function goTo(i, st = 0, back = false) {
    i = Math.max(0, Math.min(N - 1, i));
    if (i === idx) { setStep(st); return; }
    leave(idx);
    idx = i; step = Math.max(0, Math.min(st, maxStep(i)));
    enter(idx, step, back);
    hud();
  }
  function setStep(st) {
    st = Math.max(0, Math.min(st, maxStep(idx)));
    const instant = Math.abs(st - step) > 1;
    step = st;
    apply(slides[idx], step, instant);
    hud();
  }
  const next = () => (step < maxStep(idx) ? setStep(step + 1) : idx < N - 1 && goTo(idx + 1));
  const prev = () => (step > 0 ? setStep(step - 1) : idx > 0 && goTo(idx - 1, maxStep(idx - 1), true));

  function fromHash() {
    const m = /^#(\d+)(?:[\/.](\d+))?$/.exec(location.hash);
    if (!m) return false;
    const i = +m[1] - 1;
    if (i === idx && (+m[2] || 0) === step) return true;
    goTo(i, +m[2] || 0, !!m[2]);
    return true;
  }
  addEventListener('hashchange', fromHash);

  /* ---------- teclado ---------- */
  const help = $('#help'), zoom = $('#zoom');
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (!zoom.hidden) { if (e.key === 'Escape') closeZoom(); else if (e.key === '+' || e.key === '=') zoomBy(1.3); else if (e.key === '-') zoomBy(1 / 1.3); else if (e.key === '0') fitZoom(); return; }
    switch (e.key) {
      case 'ArrowRight': case 'ArrowDown': case 'PageDown': case ' ': case 'Enter': e.preventDefault(); next(); break;
      case 'ArrowLeft': case 'ArrowUp': case 'PageUp': case 'Backspace': e.preventDefault(); prev(); break;
      case 'Home': goTo(0); break;
      case 'End': goTo(N - 1, maxStep(N - 1), true); break;
      case 'f': case 'F': document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.(); break;
      case '?': help.hidden = !help.hidden; break;
      case 'Escape': help.hidden = true; break;
    }
  });
  help.addEventListener('click', () => { help.hidden = true; });

  /* ---------- zoom / pan ---------- */
  const zimg = $('img', zoom);
  const Z = { s: 1, x: 0, y: 0, fit: 1 };
  const paintZoom = () => { zimg.style.transform = `translate(${Z.x}px,${Z.y}px) scale(${Z.s})`; };
  function fitZoom() {
    const w = zimg.naturalWidth || 1000, h = zimg.naturalHeight || 700;
    Z.fit = Z.s = Math.min(innerWidth / w, innerHeight / h) * .96;
    Z.x = (innerWidth - w * Z.s) / 2; Z.y = (innerHeight - h * Z.s) / 2;
    paintZoom();
  }
  function zoomAt(f, cx, cy) {
    const ns = Math.max(Z.fit * .5, Math.min(Z.s * f, 12));
    f = ns / Z.s;
    Z.x = cx - (cx - Z.x) * f; Z.y = cy - (cy - Z.y) * f; Z.s = ns; paintZoom();
  }
  const zoomBy = f => zoomAt(f, innerWidth / 2, innerHeight / 2);
  function openZoom(src) {
    zimg.onload = () => { zimg.style.width = zimg.naturalWidth + 'px'; zimg.style.height = zimg.naturalHeight + 'px'; fitZoom(); };
    zimg.src = src; zoom.hidden = false;
    if (zimg.complete && zimg.naturalWidth) zimg.onload();
  }
  function closeZoom() { zoom.hidden = true; zimg.removeAttribute('src'); }
  document.addEventListener('click', e => {
    const f = e.target.closest('.zoomable');
    if (f && f.closest('.slide.active')) openZoom(f.dataset.zoom);
  });
  zoom.addEventListener('wheel', e => { e.preventDefault(); zoomAt(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.clientX, e.clientY); }, { passive: false });
  zoom.addEventListener('dblclick', fitZoom);
  let drag = null;
  zoom.addEventListener('pointerdown', e => { drag = { x: e.clientX - Z.x, y: e.clientY - Z.y, moved: false, sx: e.clientX, sy: e.clientY }; zoom.setPointerCapture(e.pointerId); zoom.classList.add('drag'); });
  zoom.addEventListener('pointermove', e => { if (!drag) return; Z.x = e.clientX - drag.x; Z.y = e.clientY - drag.y; if (Math.abs(e.clientX - drag.sx) + Math.abs(e.clientY - drag.sy) > 4) drag.moved = true; paintZoom(); });
  zoom.addEventListener('pointerup', e => { const wasClick = drag && !drag.moved && e.target === zoom; drag = null; zoom.classList.remove('drag'); if (wasClick) closeZoom(); });

  /* ---------- inicio ---------- */
  document.fonts?.ready.finally(() => { if (!fromHash()) goTo(0); });
})();

(() => {
  'use strict';

  const DATA = window.WEARABLE_3D_DATA;
  const canvas = document.getElementById('wa3d-canvas');
  if (!DATA || !canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const LAYERS = DATA.layers;
  const SCENARIOS = DATA.scenarios;

  const VIEWS = {
    iso: { yaw: -0.50, pitch: 0.42 },
    front: { yaw: 0.0, pitch: 0.14 },
    side: { yaw: -1.16, pitch: 0.34 },
    top: { yaw: -0.18, pitch: 1.24 },
  };

  const reducedPref = window.matchMedia('(prefers-reduced-motion: reduce)');
  let reducedMotion = reducedPref.matches;
  let motionPaused = reducedMotion;
  try {
    if (localStorage.getItem('wa-motion-pause') === '1') motionPaused = true;
  } catch (_) {}

  const state = {
    caseIdx: 0,
    activeLayer: null,
    hoverLayer: null,
    layout: 'prism',      // 'prism' | 'cascade'
    layoutMorph: 0.0,     // 0 = prism, 1 = cascade
    yaw: VIEWS.iso.yaw,
    pitch: VIEWS.iso.pitch,
    targetYaw: VIEWS.iso.yaw,
    targetPitch: VIEWS.iso.pitch,
    zoom: 1.0,
    targetZoom: 1.0,
    explode: 0.84,
    targetExplode: 0.84,
    tFloat: 32,
    tIdx: 32,
    playing: false,
    touring: false,
    tourStep: 0,
    tourTimer: 0,
    dragging: false,
    dragMoved: false,
    dragDist: 0,
    userMoved: false,
    lastX: 0,
    lastY: 0,
    hitPolys: [],
    alphas: LAYERS.map(() => 1.0),
    w: 760,
    h: 510,
    dpr: 1,
    lastTs: 0,
    idleTime: 0,
    inView: true,
  };

  const $ = (id) => document.getElementById(id);
  const caseBtns = Array.from(document.querySelectorAll('.wa3d-case-btn'));
  const layerBtns = Array.from(document.querySelectorAll('.wa3d-layer-row'));
  const camBtns = Array.from(document.querySelectorAll('.wa3d-cam-btn'));
  const layoutBtns = Array.from(document.querySelectorAll('.wa3d-layout-btn'));
  const timeInput = $('wa3d-time');
  const timeOut = $('wa3d-time-out');
  const explodeInput = $('wa3d-explode');
  const explodeOut = $('wa3d-explode-out');
  const playBtn = $('wa3d-play');
  const tourBtn = $('wa3d-tour');

  function currentCase() {
    return SCENARIOS[state.caseIdx];
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (ch) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    }[ch]));
  }

  function setPressedCam(viewName) {
    camBtns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.view === viewName)));
  }

  function updateReadout() {
    const c = currentCase();
    const s = c.series;
    const n = s.labels.length;
    const idx = Math.max(0, Math.min(n - 1, Math.round(state.tFloat)));
    state.tIdx = idx;
    if (timeInput) timeInput.value = String(idx);
    if (timeOut) timeOut.textContent = s.labels[idx] || `t=${idx}`;
    const roA = $('wa3d-ro-a');
    const roB = $('wa3d-ro-b');
    const roC = $('wa3d-ro-c');
    if (roA) roA.textContent = s.readoutA[idx] || '—';
    if (roB) roB.textContent = s.readoutB[idx] || '—';
    if (roC) roC.textContent = s.readoutC[idx] || '—';
  }

  function updateInspector() {
    const c = currentCase();
    const detail = $('wa3d-detail');
    const storyText = $('wa3d-story-text');
    if (!detail) return;
    if (!state.activeLayer) {
      detail.style.borderLeftColor = c.color;
      $('wa3d-detail-title').textContent = 'Quick Brief · All 6 layers';
      $('wa3d-detail-tag').textContent = c.evidenceScope;
      $('wa3d-detail-now').innerHTML =
        '<span class="wa3d-pill-lbl lbl-now">FRONTIER NOW</span> ' + escapeHtml(c.frontierNow);
      $('wa3d-detail-problem').innerHTML =
        '<span class="wa3d-pill-lbl lbl-prob">OPEN PROBLEM</span> ' + escapeHtml(c.openProblem);
      $('wa3d-detail-limit').innerHTML =
        '<span class="wa3d-pill-lbl lbl-warn">WATCH OUT</span> ' + escapeHtml(c.watchOut);
      if (storyText) storyText.textContent = c.overviewCue;
      $('wa3d-axis-note').textContent =
        'Drag to orbit · Click any slice · X: Time · Y: Signal & effect · Z: 6 Stack Layers';
      return;
    }
    const ly = LAYERS.find((item) => item.id === state.activeLayer);
    if (!ly) return;
    detail.style.borderLeftColor = ly.color;
    $('wa3d-detail-title').textContent = `${ly.index}. ${ly.name}`;
    $('wa3d-detail-tag').textContent = ly.atlasLabel;
    $('wa3d-detail-now').innerHTML =
      '<span class="wa3d-pill-lbl lbl-now">IN THIS TRACK</span> ' + escapeHtml(c.layerNotes[ly.id] || ly.how);
    $('wa3d-detail-problem').innerHTML =
      '<span class="wa3d-pill-lbl lbl-prob">KEY QUESTION</span> ' + escapeHtml(ly.asks);
    $('wa3d-detail-limit').innerHTML =
      '<span class="wa3d-pill-lbl lbl-warn">WATCH OUT</span> ' + escapeHtml(c.layerLimits[ly.id] || '');
    if (storyText) storyText.textContent = ly.plainCue;
    $('wa3d-axis-note').textContent =
      ly.id === 'evidence'
        ? `Focused Layer #6 (${ly.name}) · ${c.shortTitle}`
        : `Focused Layer #${ly.index} (${ly.name}) · ${c.shortTitle}`;
  }

  function selectCase(id) {
    const idx = SCENARIOS.findIndex((s) => s.id === id);
    if (idx < 0) return;
    state.caseIdx = idx;
    const c = currentCase();
    caseBtns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.case === id)));

    const badge = $('wa3d-badge');
    if (badge) {
      badge.className = 'wa3d-badge ' + c.badgeTone;
      badge.textContent = c.badge;
    }
    $('wa3d-title').textContent = c.title;
    const bestFit = $('wa3d-best-fit');
    if (bestFit) bestFit.textContent = c.bestFit;
    $('wa3d-leg-a').textContent = c.legendA;
    $('wa3d-leg-b').textContent = c.legendB;

    const recLabel = c.counts.secondary > 0
      ? `${c.counts.accepted} + ${c.counts.secondary} linked`
      : `${c.counts.accepted} primary`;
    $('wa3d-kpi-records').textContent = recLabel;
    $('wa3d-kpi-signals').textContent = `${c.counts.signals} verified`;

    const linksWrap = $('wa3d-links');
    if (linksWrap) {
      linksWrap.innerHTML = c.links
        .map((lk) => `<a href="${escapeHtml(lk.href)}">${escapeHtml(lk.label)}</a>`)
        .join('');
    }
    const colLink = $('wa3d-col-link');
    if (colLink) colLink.setAttribute('href', c.columnHref + '#column-tree');

    const n = c.series.labels.length;
    if (timeInput) timeInput.max = String(n - 1);
    state.tFloat = Math.floor(n * 0.50);
    updateReadout();
    updateInspector();
  }

  function selectLayer(layerId, moveCamera = true) {
    state.activeLayer = layerId || null;
    layerBtns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.layer === state.activeLayer)));
    if (moveCamera) {
      if (state.activeLayer) {
        const ly = LAYERS.find((item) => item.id === state.activeLayer);
        if (ly && ly.camera) {
          state.targetYaw = ly.camera.yaw;
          state.targetPitch = ly.camera.pitch;
          state.targetExplode = Math.max(state.targetExplode, 0.78);
          if (explodeInput) explodeInput.value = String(Math.round(state.targetExplode * 100));
          if (explodeOut) explodeOut.textContent = `${Math.round(state.targetExplode * 100)}%`;
          setPressedCam('');
        }
      } else {
        state.targetYaw = VIEWS.iso.yaw;
        state.targetPitch = VIEWS.iso.pitch;
        setPressedCam('iso');
      }
    }
    updateInspector();
  }

  function stopTour() {
    if (!state.touring) return;
    state.touring = false;
    if (tourBtn) {
      tourBtn.setAttribute('aria-pressed', 'false');
      tourBtn.textContent = 'Guided tour';
    }
  }

  function stopPlay() {
    if (!state.playing) return;
    state.playing = false;
    if (playBtn) {
      playBtn.setAttribute('aria-pressed', 'false');
      playBtn.textContent = 'Play scan';
    }
  }

  window.wearableAI3D = {
    selectCase(id) {
      stopTour();
      selectCase(id);
    },
    selectLayer(id) {
      stopTour();
      selectLayer(id, true);
    },
  };

  caseBtns.forEach((b) => b.addEventListener('click', () => {
    stopTour();
    selectCase(b.dataset.case);
  }));

  layerBtns.forEach((b) => b.addEventListener('click', () => {
    stopTour();
    const id = b.dataset.layer;
    selectLayer(state.activeLayer === id ? null : id, true);
  }));

  const showAllBtn = $('wa3d-show-all');
  if (showAllBtn) {
    showAllBtn.addEventListener('click', () => {
      stopTour();
      selectLayer(null, true);
    });
  }

  layoutBtns.forEach((b) => b.addEventListener('click', () => {
    state.layout = b.dataset.layout;
    layoutBtns.forEach((btn) => btn.setAttribute('aria-pressed', String(btn.dataset.layout === state.layout)));
    if (state.layout === 'cascade') {
      state.targetYaw = -0.34;
      state.targetPitch = 0.28;
      setPressedCam('');
    } else {
      state.targetYaw = VIEWS.iso.yaw;
      state.targetPitch = VIEWS.iso.pitch;
      setPressedCam('iso');
    }
  }));

  camBtns.forEach((b) => b.addEventListener('click', () => {
    stopTour();
    const v = b.dataset.view;
    if (v === 'reset') {
      state.userMoved = false;
      state.idleTime = 0;
      state.layout = 'prism';
      layoutBtns.forEach((btn) => btn.setAttribute('aria-pressed', String(btn.dataset.layout === 'prism')));
      state.targetYaw = VIEWS.iso.yaw;
      state.targetPitch = VIEWS.iso.pitch;
      state.targetZoom = 1.0;
      state.targetExplode = 0.84;
      if (explodeInput) explodeInput.value = '84';
      if (explodeOut) explodeOut.textContent = '84%';
      selectLayer(null, false);
      setPressedCam('iso');
      return;
    }
    if (VIEWS[v]) {
      state.targetYaw = VIEWS[v].yaw;
      state.targetPitch = VIEWS[v].pitch;
      setPressedCam(v);
    }
  }));

  const zoomInBtn = $('wa3d-zoom-in');
  const zoomOutBtn = $('wa3d-zoom-out');
  if (zoomInBtn) zoomInBtn.addEventListener('click', () => { state.targetZoom = Math.min(1.42, state.targetZoom + 0.14); });
  if (zoomOutBtn) zoomOutBtn.addEventListener('click', () => { state.targetZoom = Math.max(0.72, state.targetZoom - 0.14); });

  if (timeInput) {
    timeInput.addEventListener('input', () => {
      stopPlay();
      state.tFloat = Number(timeInput.value);
      updateReadout();
    });
  }

  if (explodeInput) {
    explodeInput.addEventListener('input', () => {
      const v = Number(explodeInput.value);
      state.targetExplode = v / 100;
      if (explodeOut) explodeOut.textContent = `${v}%`;
    });
  }

  if (playBtn) {
    playBtn.addEventListener('click', () => {
      state.playing = !state.playing;
      playBtn.setAttribute('aria-pressed', String(state.playing));
      playBtn.textContent = state.playing ? 'Pause scan' : 'Play scan';
    });
  }

  if (tourBtn) {
    tourBtn.addEventListener('click', () => {
      if (state.touring) {
        stopTour();
        return;
      }
      state.touring = true;
      state.tourStep = 0;
      state.tourTimer = 0;
      tourBtn.setAttribute('aria-pressed', 'true');
      tourBtn.textContent = 'Stop tour (1/6)';
      selectLayer(LAYERS[0].id, true);
    });
  }

  function currentDrift() {
    return (!state.activeLayer && !state.dragging && !state.userMoved && !motionPaused)
      ? Math.sin(state.idleTime * 0.42) * 0.032
      : 0;
  }

  window.addEventListener('wearable-motion', (e) => {
    const active = Boolean(e.detail && e.detail.active);
    if (!active && !motionPaused) {
      const drift = currentDrift();
      state.yaw += drift;
      state.targetYaw += drift;
      state.idleTime = 0;
      stopPlay();
      stopTour();
    }
    motionPaused = reducedMotion || !active;
  });

  if (reducedPref.addEventListener) {
    reducedPref.addEventListener('change', () => {
      reducedMotion = reducedPref.matches;
      let savedPaused = false;
      try { savedPaused = localStorage.getItem('wa-motion-pause') === '1'; } catch (_) {}
      motionPaused = reducedMotion || savedPaused;
    });
  }

  function pointInQuad(px, py, quad) {
    let sign = 0;
    for (let i = 0; i < 4; i++) {
      const a = quad[i];
      const b = quad[(i + 1) % 4];
      const cross = (b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0]);
      if (Math.abs(cross) < 1e-4) continue;
      const s = cross > 0 ? 1 : -1;
      if (sign === 0) sign = s;
      else if (sign !== s) return false;
    }
    return true;
  }

  function pickLayer(mx, my) {
    for (let i = state.hitPolys.length - 1; i >= 0; i--) {
      const item = state.hitPolys[i];
      if (pointInQuad(mx, my, item.quad)) return item.id;
    }
    return null;
  }

  canvas.addEventListener('pointerdown', (e) => {
    if (typeof canvas.setPointerCapture === 'function') canvas.setPointerCapture(e.pointerId);
    const drift = currentDrift();
    state.yaw += drift;
    state.targetYaw = state.yaw;
    state.targetPitch = state.pitch;
    state.idleTime = 0;
    state.dragging = true;
    state.dragMoved = false;
    state.dragDist = 0;
    state.lastX = e.clientX;
    state.lastY = e.clientY;
    canvas.classList.add('dragging');
  });

  canvas.addEventListener('pointermove', (e) => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    if (state.dragging) {
      const rawDx = e.clientX - state.lastX;
      const rawDy = e.clientY - state.lastY;
      state.lastX = e.clientX;
      state.lastY = e.clientY;
      state.dragDist += Math.hypot(rawDx, rawDy);
      if (state.dragDist > 5) {
        state.dragMoved = true;
        state.userMoved = true;
        stopTour();
        setPressedCam('');
      }
      const dx = Math.max(-50, Math.min(50, rawDx));
      const dy = Math.max(-50, Math.min(50, rawDy));
      state.targetYaw = Math.max(-1.45, Math.min(1.45, state.targetYaw - dx * 0.0038));
      state.targetPitch = Math.max(0.05, Math.min(1.36, state.targetPitch + dy * 0.0034));
      return;
    }
    const hit = pickLayer(mx, my);
    state.hoverLayer = hit;
    canvas.classList.toggle('hovering-layer', Boolean(hit));
  });

  canvas.addEventListener('pointerup', (e) => {
    if (!state.dragging) return;
    state.dragging = false;
    canvas.classList.remove('dragging');
    if (!state.dragMoved) {
      const rect = canvas.getBoundingClientRect();
      const hit = pickLayer(e.clientX - rect.left, e.clientY - rect.top);
      if (hit) {
        stopTour();
        selectLayer(state.activeLayer === hit ? null : hit, true);
      }
    }
  });

  canvas.addEventListener('pointercancel', () => {
    state.dragging = false;
    canvas.classList.remove('dragging');
  });

  canvas.addEventListener('pointerleave', () => {
    if (!state.dragging) {
      state.hoverLayer = null;
      canvas.classList.remove('hovering-layer');
    }
  });

  canvas.addEventListener('wheel', (e) => {
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    state.targetZoom = Math.max(0.72, Math.min(1.42, state.targetZoom - e.deltaY * 0.0012));
  }, { passive: false });

  function resize() {
    const rect = canvas.parentElement.getBoundingClientRect();
    state.w = Math.max(280, rect.width);
    state.h = Math.max(320, rect.height);
    state.dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(state.w * state.dpr);
    canvas.height = Math.round(state.h * state.dpr);
    ctx.setTransform(state.dpr, 0, 0, state.dpr, 0, 0);
  }
  window.addEventListener('resize', resize);
  if (typeof ResizeObserver !== 'undefined') new ResizeObserver(resize).observe(canvas.parentElement);
  resize();

  if (typeof IntersectionObserver !== 'undefined') {
    new IntersectionObserver((entries) => {
      state.inView = entries[0].isIntersecting;
    }, { threshold: 0.02 }).observe(canvas);
  }

  function makeCamera(yaw, pitch, zoom, w, h) {
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const cp = Math.cos(pitch), sp = Math.sin(pitch);
    const fov = Math.min(w * (w < 540 ? 0.84 : 0.94), h * 1.10) * zoom;
    const dist = 8.5;
    const cx = w * (w < 540 ? 0.62 : 0.61);
    const cyScr = h * 0.48;
    return function project(x, y, z) {
      const rx = x * cy - z * sy;
      const rz = x * sy + z * cy;
      const ry = y * cp - rz * sp;
      const rz2 = y * sp + rz * cp;
      const k = fov / (dist - rz2);
      return [cx + rx * k, cyScr - ry * k, rz2];
    };
  }

  function poly(pts) {
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.closePath();
  }

  function roundedRect(x, y, w, h, r) {
    ctx.beginPath();
    if (typeof ctx.roundRect === 'function') {
      ctx.roundRect(x, y, w, h, r);
      return;
    }
    const rr = Math.min(r, w / 2, h / 2);
    ctx.moveTo(x + rr, y);
    ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr);
    ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr);
    ctx.closePath();
  }

  function drawLayer(ly, idx, baseY, zShift, proj, c, alpha, isFocused, isHovered) {
    const halfX = 2.02;
    const halfZ = 0.48;
    const s = c.series;
    const n = s.labels.length;
    const tFrac = state.tIdx / Math.max(n - 1, 1);
    const scanX = -halfX + 0.08 + tFrac * (2 * halfX - 0.16);
    const xAt = (i, total) => -halfX + 0.08 + (i / Math.max(total - 1, 1)) * (2 * halfX - 0.16);

    const c0 = proj(-halfX, baseY, zShift - halfZ);
    const c1 = proj(halfX, baseY, zShift - halfZ);
    const c2 = proj(halfX, baseY, zShift + halfZ);
    const c3 = proj(-halfX, baseY, zShift + halfZ);
    state.hitPolys.push({ id: ly.id, quad: [c0, c1, c2, c3] });

    ctx.save();
    ctx.globalAlpha = alpha;

    // Subtle floating shadow under each glass slab
    const shOff = 0.065;
    poly([
      proj(-halfX, baseY - shOff, zShift - halfZ),
      proj(halfX, baseY - shOff, zShift - halfZ),
      proj(halfX, baseY - shOff, zShift + halfZ),
      proj(-halfX, baseY - shOff, zShift + halfZ),
    ]);
    ctx.fillStyle = isFocused ? 'rgba(24, 30, 59, 0.09)' : 'rgba(24, 30, 59, 0.036)';
    ctx.fill();

    // Translucent glass slab
    poly([c0, c1, c2, c3]);
    ctx.fillStyle = isFocused ? '#ffffff' : ly.tint;
    ctx.fill();
    ctx.lineWidth = isFocused ? 2.2 : (isHovered ? 1.7 : 1.05);
    ctx.strokeStyle = isFocused || isHovered ? ly.color : ly.border;
    ctx.stroke();

    // Leading edge accent trim
    ctx.beginPath();
    ctx.moveTo(c3[0], c3[1]);
    ctx.lineTo(c2[0], c2[1]);
    ctx.lineWidth = isFocused ? 3.2 : 1.9;
    ctx.strokeStyle = ly.color;
    ctx.globalAlpha = alpha * (isFocused ? 0.96 : 0.56);
    ctx.stroke();
    ctx.globalAlpha = alpha;

    // Fine interior grid
    ctx.strokeStyle = 'rgba(24, 30, 59, 0.06)';
    ctx.lineWidth = 0.8;
    for (let g = 1; g < 6; g++) {
      const gx = -halfX + (g / 6) * 2 * halfX;
      const pA = proj(gx, baseY, zShift - halfZ);
      const pB = proj(gx, baseY, zShift + halfZ);
      ctx.beginPath();
      ctx.moveTo(pA[0], pA[1]);
      ctx.lineTo(pB[0], pB[1]);
      ctx.stroke();
    }

    const midA = proj(-halfX, baseY, zShift);
    const midB = proj(halfX, baseY, zShift);
    ctx.beginPath();
    ctx.setLineDash([4, 4]);
    ctx.moveTo(midA[0], midA[1]);
    ctx.lineTo(midB[0], midB[1]);
    ctx.strokeStyle = 'rgba(24, 30, 59, 0.13)';
    ctx.stroke();
    ctx.setLineDash([]);

    const yLift = baseY + 0.17;
    const amp = 0.21;

    if (ly.id === 'sensing') {
      // Layer 1: Multi-channel raw body waveforms (stream A teal + stream B indigo)
      const zA = zShift - 0.19;
      const zB = zShift + 0.19;
      const ptsA = s.rawA.map((v, i) => proj(xAt(i, s.rawA.length), yLift + v * amp, zA));
      const ptsB = s.rawB.map((v, i) => proj(xAt(i, s.rawB.length), yLift + v * amp, zB));
      const baseA = s.rawA.map((_, i) => proj(xAt(i, s.rawA.length), baseY, zA));
      const baseB = s.rawB.map((_, i) => proj(xAt(i, s.rawB.length), baseY, zB));

      // Translucent curtains
      ctx.beginPath();
      ptsA.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = baseA.length - 1; i >= 0; i--) ctx.lineTo(baseA[i][0], baseA[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(8, 127, 140, 0.15)';
      ctx.fill();

      ctx.beginPath();
      ptsB.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = baseB.length - 1; i >= 0; i--) ctx.lineTo(baseB[i][0], baseB[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(82, 102, 200, 0.14)';
      ctx.fill();

      ctx.lineJoin = 'round';
      ctx.lineCap = 'round';
      ctx.beginPath();
      ptsA.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#087f8c';
      ctx.lineWidth = 2.4;
      ctx.stroke();

      ctx.beginPath();
      ptsB.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#5266c8';
      ctx.lineWidth = 2.2;
      ctx.stroke();

      // Active scanner beads
      const bi = Math.min(ptsA.length - 1, state.tIdx);
      [[ptsA[bi], '#087f8c'], [ptsB[bi], '#5266c8']].forEach(([pt, col]) => {
        ctx.beginPath();
        ctx.arc(pt[0], pt[1], 4.4, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
        ctx.lineWidth = 2.3;
        ctx.strokeStyle = col;
        ctx.stroke();
      });
    } else if (ly.id === 'representation') {
      // Layer 2: Cross-modal token/patch bars + arching cross-sensor alignment bridges
      const nb = s.tokensA.length;
      const bw = 0.05;
      for (let i = 0; i < nb; i++) {
        const x = xAt(i, nb);
        const hA = Math.max(0.03, s.tokensA[i] * 0.38);
        const hB = Math.max(0.03, s.tokensB[i] * 0.38);
        poly([
          proj(x - bw, baseY, zShift - 0.20),
          proj(x + bw, baseY, zShift - 0.20),
          proj(x + bw, baseY + hA, zShift - 0.20),
          proj(x - bw, baseY + hA, zShift - 0.20),
        ]);
        ctx.fillStyle = 'rgba(8, 127, 140, 0.72)';
        ctx.fill();

        poly([
          proj(x - bw, baseY, zShift + 0.20),
          proj(x + bw, baseY, zShift + 0.20),
          proj(x + bw, baseY + hB, zShift + 0.20),
          proj(x - bw, baseY + hB, zShift + 0.20),
        ]);
        ctx.fillStyle = 'rgba(37, 84, 204, 0.72)';
        ctx.fill();

        // Cross-sensor alignment bridges every 3rd token
        if (i % 3 === 1) {
          const pA = proj(x, baseY + hA, zShift - 0.20);
          const pMid = proj(x, baseY + Math.max(hA, hB) + 0.14, zShift);
          const pB = proj(x, baseY + hB, zShift + 0.20);
          ctx.beginPath();
          ctx.moveTo(pA[0], pA[1]);
          ctx.quadraticCurveTo(pMid[0], pMid[1], pB[0], pB[1]);
          ctx.strokeStyle = 'rgba(37, 84, 204, 0.44)';
          ctx.lineWidth = 1.25;
          ctx.stroke();
        }
      }
    } else if (ly.id === 'measure') {
      // Layer 3: Continuous digital measure ribbon + calibration uncertainty envelope + clinical threshold
      const mAmp = 0.42;
      const hiPts = s.measure.map((v, i) => proj(xAt(i, s.measure.length), baseY + Math.min(1, v + s.measureBand[i]) * mAmp, zShift));
      const loPts = s.measure.map((v, i) => proj(xAt(i, s.measure.length), baseY + Math.max(0.02, v - s.measureBand[i]) * mAmp, zShift));
      const midPts = s.measure.map((v, i) => proj(xAt(i, s.measure.length), baseY + v * mAmp, zShift));

      // Threshold plane at 0.62
      const thA = proj(-halfX + 0.08, baseY + 0.62 * mAmp, zShift - 0.26);
      const thB = proj(halfX - 0.08, baseY + 0.62 * mAmp, zShift - 0.26);
      const thC = proj(halfX - 0.08, baseY + 0.62 * mAmp, zShift + 0.26);
      const thD = proj(-halfX + 0.08, baseY + 0.62 * mAmp, zShift + 0.26);
      poly([thA, thB, thC, thD]);
      ctx.fillStyle = 'rgba(185, 121, 54, 0.08)';
      ctx.fill();
      ctx.beginPath();
      ctx.setLineDash([4, 4]);
      const l1 = proj(-halfX + 0.08, baseY + 0.62 * mAmp, zShift);
      const l2 = proj(halfX - 0.08, baseY + 0.62 * mAmp, zShift);
      ctx.moveTo(l1[0], l1[1]);
      ctx.lineTo(l2[0], l2[1]);
      ctx.strokeStyle = 'rgba(185, 121, 54, 0.56)';
      ctx.lineWidth = 1.2;
      ctx.stroke();
      ctx.setLineDash([]);

      // Uncertainty band
      ctx.beginPath();
      hiPts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = loPts.length - 1; i >= 0; i--) ctx.lineTo(loPts[i][0], loPts[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(15, 118, 110, 0.20)';
      ctx.fill();

      ctx.beginPath();
      midPts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#0f766e';
      ctx.lineWidth = 2.8;
      ctx.stroke();

      const mi = Math.min(midPts.length - 1, state.tIdx);
      ctx.beginPath();
      ctx.arc(midPts[mi][0], midPts[mi][1], 4.8, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff';
      ctx.fill();
      ctx.lineWidth = 2.4;
      ctx.strokeStyle = '#0f766e';
      ctx.stroke();
    } else if (ly.id === 'causal') {
      // Layer 4: Diverging Factual vs Counterfactual trajectories + shaded treatment-effect Delta bridge
      const cAmp = 0.42;
      const zFact = zShift - 0.16;
      const zCf = zShift + 0.16;
      const ptsF = s.factual.map((v, i) => proj(xAt(i, s.factual.length), baseY + v * cAmp, zFact));
      const ptsCF = s.counterfactual.map((v, i) => proj(xAt(i, s.counterfactual.length), baseY + v * cAmp, zCf));

      // Shaded Delta surface between factual & counterfactual
      ctx.beginPath();
      ptsF.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = ptsCF.length - 1; i >= 0; i--) ctx.lineTo(ptsCF[i][0], ptsCF[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(82, 102, 200, 0.17)';
      ctx.fill();

      // Delta connector sticks
      for (let i = 0; i < ptsF.length; i += 4) {
        const diff = Math.abs(s.counterfactual[i] - s.factual[i]);
        if (diff < 0.04) continue;
        ctx.beginPath();
        ctx.moveTo(ptsF[i][0], ptsF[i][1]);
        ctx.lineTo(ptsCF[i][0], ptsCF[i][1]);
        ctx.strokeStyle = 'rgba(82, 102, 200, 0.42)';
        ctx.lineWidth = 1.25;
        ctx.stroke();
      }

      // Factual baseline (dashed warm amber)
      ctx.beginPath();
      ctx.setLineDash([5, 4]);
      ptsF.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#b97936';
      ctx.lineWidth = 2.4;
      ctx.stroke();
      ctx.setLineDash([]);

      // Counterfactual trajectory (solid indigo)
      ctx.beginPath();
      ptsCF.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#5266c8';
      ctx.lineWidth = 2.9;
      ctx.stroke();

      const ci = Math.min(ptsF.length - 1, state.tIdx);
      [[ptsF[ci], '#b97936'], [ptsCF[ci], '#5266c8']].forEach(([pt, col]) => {
        ctx.beginPath();
        ctx.arc(pt[0], pt[1], 4.4, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
        ctx.lineWidth = 2.3;
        ctx.strokeStyle = col;
        ctx.stroke();
      });

      if ((isFocused || state.w >= 620) && state.w >= 480) {
        const endCF = ptsCF[ptsCF.length - 1];
        const endF = ptsF[ptsF.length - 1];
        const cfIsHigher = endCF[1] <= endF[1];
        let yCF = cfIsHigher ? endCF[1] - 10 : endCF[1] + 14;
        let yF = cfIsHigher ? endF[1] + 14 : endF[1] - 10;
        if (Math.abs(yCF - yF) < 16) {
          if (cfIsHigher) {
            yCF = Math.min(endCF[1], endF[1]) - 10;
            yF = yCF + 18;
          } else {
            yF = Math.min(endCF[1], endF[1]) - 10;
            yCF = yF + 18;
          }
        }
        ctx.font = '600 9.5px "DM Mono", monospace';
        ctx.textAlign = 'right';
        ctx.fillStyle = '#384aa8';
        ctx.fillText(c.counterfactualLabel || 'With action (Δ)', Math.min(state.w - 10, endCF[0] + 18), yCF);
        if (isFocused) {
          ctx.fillStyle = '#995c1e';
          ctx.fillText(c.factualLabel || 'No action', Math.min(state.w - 10, endF[0] + 16), yF);
        }
      }
    } else if (ly.id === 'action') {
      // Layer 5: Closed-loop controller curve + twin update beacon pillars
      const aAmp = 0.40;
      const pts = s.action.map((v, i) => proj(xAt(i, s.action.length), baseY + v * aAmp, zShift));
      const basePts = s.action.map((_, i) => proj(xAt(i, s.action.length), baseY, zShift));

      ctx.beginPath();
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = basePts.length - 1; i >= 0; i--) ctx.lineTo(basePts[i][0], basePts[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(126, 92, 168, 0.16)';
      ctx.fill();

      ctx.beginPath();
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#7e5ca8';
      ctx.lineWidth = 2.7;
      ctx.stroke();

      // Glowing vertical closed-loop action / twin-recalibration beacons
      (s.actionPulses || []).forEach((pi) => {
        const idxSafe = Math.min(s.action.length - 1, Math.max(0, pi));
        const px = xAt(idxSafe, s.action.length);
        const topY = baseY + s.action[idxSafe] * aAmp + 0.12;
        const p0 = proj(px, baseY, zShift);
        const p1 = proj(px, topY, zShift);
        ctx.beginPath();
        ctx.moveTo(p0[0], p0[1]);
        ctx.lineTo(p1[0], p1[1]);
        ctx.strokeStyle = '#7e5ca8';
        ctx.lineWidth = 2.1;
        ctx.stroke();

        // Ripple ellipse on slab surface
        ctx.beginPath();
        ctx.ellipse(p0[0], p0[1], 9, 4, 0, 0, Math.PI * 2);
        ctx.strokeStyle = 'rgba(126, 92, 168, 0.45)';
        ctx.lineWidth = 1.2;
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(p1[0], p1[1], 4.2, 0, Math.PI * 2);
        ctx.fillStyle = '#7e5ca8';
        ctx.fill();
        ctx.lineWidth = 1.6;
        ctx.strokeStyle = '#ffffff';
        ctx.stroke();
      });
    } else if (ly.id === 'evidence') {
      // Layer 6: 4 Stepped 3D isometric Evidence Maturity columns
      const stages = s.evidenceStages || [];
      const colColors = ['#087f8c', '#2554cc', '#7e5ca8', '#b97936'];
      const nSt = stages.length;
      const bw = 0.32;
      const bz = 0.22;
      stages.forEach((st, i) => {
        const cx = -halfX + 0.56 + (i / Math.max(nSt - 1, 1)) * (2 * halfX - 1.12);
        const bh = Math.max(0.06, st.score * 0.42);
        const col = colColors[i % colColors.length];

        // Front face
        poly([
          proj(cx - bw, baseY, zShift + bz),
          proj(cx + bw, baseY, zShift + bz),
          proj(cx + bw, baseY + bh, zShift + bz),
          proj(cx - bw, baseY + bh, zShift + bz),
        ]);
        ctx.fillStyle = col + 'cc';
        ctx.fill();

        // Right side face
        poly([
          proj(cx + bw, baseY, zShift + bz),
          proj(cx + bw, baseY, zShift - bz),
          proj(cx + bw, baseY + bh, zShift - bz),
          proj(cx + bw, baseY + bh, zShift + bz),
        ]);
        ctx.fillStyle = col + '88';
        ctx.fill();

        // Top cap
        poly([
          proj(cx - bw, baseY + bh, zShift - bz),
          proj(cx + bw, baseY + bh, zShift - bz),
          proj(cx + bw, baseY + bh, zShift + bz),
          proj(cx - bw, baseY + bh, zShift + bz),
        ]);
        ctx.fillStyle = col;
        ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 0.9;
        ctx.stroke();

        // Place stage label cleanly on the unobstructed foreground apron of Layer 6
        if (state.w >= 430 || isFocused) {
          const lblPt = proj(cx, baseY - 0.04, zShift + halfZ + 0.16);
          ctx.font = '600 9.5px "DM Mono", monospace';
          ctx.fillStyle = '#181e3b';
          ctx.textAlign = 'center';
          ctx.fillText(st.label, lblPt[0], lblPt[1] + 5);
        }
      });
    }

    // Time-slice crosshair on time-based layers (1..5)
    if (ly.id !== 'evidence') {
      const s0 = proj(scanX, baseY, zShift - halfZ);
      const s1 = proj(scanX, baseY, zShift + halfZ);
      ctx.beginPath();
      ctx.moveTo(s0[0], s0[1]);
      ctx.lineTo(s1[0], s1[1]);
      ctx.strokeStyle = 'rgba(212, 146, 0, 0.78)';
      ctx.lineWidth = 1.65;
      ctx.stroke();
    }

    // Crisp left-edge floating 3D pill label
    if (state.explode > 0.16 || isFocused) {
      const compact = state.w < 580;
      const shortNames = {
        sensing: 'Signals',
        representation: 'Models',
        measure: 'Scores',
        causal: 'What-If',
        action: 'Twins',
        evidence: 'Proof',
      };
      const anchor = proj(-halfX - (compact ? 0.28 : 0.22), baseY + 0.06, zShift + 0.08);
      const labelText = compact
        ? `${ly.index} · ${shortNames[ly.id] || ly.name.split(' ')[0]}`
        : `${ly.index} · ${ly.name}`;
      ctx.font = (isFocused ? '700 ' : '600 ') + (compact ? '10px' : '11.5px') + ' "DM Sans", system-ui, sans-serif';
      const tw = ctx.measureText(labelText).width;
      const pw = tw + (compact ? 12 : 16);
      const ph = compact ? 19 : 22;
      const px = Math.max(6, Math.min(state.w - pw - 8, anchor[0] - pw));
      const py = anchor[1] - ph / 2;

      const edgePt = proj(-halfX, baseY, zShift + 0.10);
      ctx.beginPath();
      ctx.moveTo(px + pw, anchor[1]);
      ctx.lineTo(edgePt[0], edgePt[1]);
      ctx.strokeStyle = isFocused ? ly.color : 'rgba(24, 30, 59, 0.22)';
      ctx.lineWidth = 1;
      ctx.stroke();

      roundedRect(px, py, pw, ph, 7);
      ctx.fillStyle = isFocused ? ly.color : 'rgba(255, 255, 255, 0.96)';
      ctx.fill();
      ctx.lineWidth = 1.15;
      ctx.strokeStyle = isFocused ? ly.color : ly.border;
      ctx.stroke();

      ctx.fillStyle = isFocused ? '#ffffff' : '#181e3b';
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillText(labelText, px + 8, py + ph / 2 + 0.5);

      state.hitPolys.push({
        id: ly.id,
        quad: [[px, py], [px + pw, py], [px + pw, py + ph], [px, py + ph]],
      });
    }

    ctx.restore();
  }

  function render(ts) {
    requestAnimationFrame(render);
    if (!state.inView && state.lastTs !== 0) {
      state.lastTs = ts;
      return;
    }
    const dt = Math.min(0.05, state.lastTs ? (ts - state.lastTs) / 1000 : 0.016);
    state.lastTs = ts;

    const c = currentCase();
    const s = c.series;
    const ease = reducedMotion ? 1.0 : Math.min(1.0, dt * 7.2);

    if (state.playing) {
      state.tFloat += dt * Math.max(5.5, s.labels.length * 0.11);
      if (state.tFloat >= s.labels.length - 1) state.tFloat = 0;
      updateReadout();
    }

    if (state.touring) {
      state.tourTimer += dt;
      if (state.tourTimer >= 3.5) {
        state.tourTimer = 0;
        state.tourStep = (state.tourStep + 1) % LAYERS.length;
        if (tourBtn) tourBtn.textContent = `Stop tour (${state.tourStep + 1}/6)`;
        selectLayer(LAYERS[state.tourStep].id, true);
      }
    }

    if (!state.dragging && !state.activeLayer && !state.userMoved && !motionPaused) {
      state.idleTime += dt;
    }
    const driftYaw = currentDrift();

    const wantMorph = state.layout === 'cascade' ? 1.0 : 0.0;
    state.layoutMorph += (wantMorph - state.layoutMorph) * ease;
    state.yaw += (state.targetYaw - state.yaw) * ease;
    state.pitch += (state.targetPitch - state.pitch) * ease;
    state.zoom += (state.targetZoom - state.zoom) * ease;
    state.explode += (state.targetExplode - state.explode) * ease;

    for (let i = 0; i < LAYERS.length; i++) {
      const ly = LAYERS[i];
      const want = !state.activeLayer ? 1.0 : (state.activeLayer === ly.id ? 1.0 : 0.17);
      state.alphas[i] += (want - state.alphas[i]) * ease;
    }

    ctx.clearRect(0, 0, state.w, state.h);

    const proj = makeCamera(state.yaw + driftYaw, state.pitch, state.zoom, state.w, state.h);
    const halfX = 2.02;
    const halfZ = 0.48;
    const spacing = 0.12 + state.explode * 0.82;
    const mid = (LAYERS.length - 1) / 2;
    const yFor = (idx) => (mid - idx) * spacing;
    const zFor = (idx) => (idx - mid) * 0.34 * state.layoutMorph;
    const topY = yFor(0);
    const botY = yFor(LAYERS.length - 1);

    // Subtle 3D prism corner guide rails
    ctx.save();
    ctx.setLineDash([4, 5]);
    ctx.strokeStyle = 'rgba(24, 30, 59, 0.12)';
    ctx.lineWidth = 1;
    [[-halfX, -halfZ], [halfX, -halfZ], [halfX, halfZ], [-halfX, halfZ]].forEach(([cx, cz]) => {
      const pTop = proj(cx, topY + 0.34, zFor(0) + cz);
      const pBot = proj(cx, botY, zFor(LAYERS.length - 1) + cz);
      ctx.beginPath();
      ctx.moveTo(pTop[0], pTop[1]);
      ctx.lineTo(pBot[0], pBot[1]);
      ctx.stroke();
    });
    ctx.setLineDash([]);

    // Vertical translucent time-scanner glass sheet across Layers 1..5
    const tFrac = state.tIdx / Math.max(s.labels.length - 1, 1);
    const scanX = -halfX + 0.08 + tFrac * (2 * halfX - 0.16);
    const botScanIdx = LAYERS.length - 2;
    poly([
      proj(scanX, yFor(botScanIdx), zFor(botScanIdx) - halfZ),
      proj(scanX, yFor(botScanIdx), zFor(botScanIdx) + halfZ),
      proj(scanX, topY + 0.38, zFor(0) + halfZ),
      proj(scanX, topY + 0.38, zFor(0) - halfZ),
    ]);
    ctx.fillStyle = 'rgba(245, 179, 25, 0.075)';
    ctx.fill();
    ctx.strokeStyle = 'rgba(201, 134, 0, 0.32)';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();

    // Sort 6 layers back-to-front by camera depth
    const order = LAYERS.map((ly, idx) => ({
      ly,
      idx,
      baseY: yFor(idx),
      zShift: zFor(idx),
      depth: proj(0, yFor(idx), zFor(idx))[2],
    })).sort((a, b) => a.depth - b.depth);

    state.hitPolys = [];
    order.forEach(({ ly, idx, baseY, zShift }) => {
      drawLayer(ly, idx, baseY, zShift, proj, c, state.alphas[idx], state.activeLayer === ly.id, state.hoverLayer === ly.id);
    });

    // Floating event-slice timestamp badge at top of scanner plane
    ctx.save();
    ctx.font = '600 10.5px "DM Mono", monospace';
    const scanTop = proj(scanX, topY + 0.44, zFor(0));
    const scanLbl = s.labels[state.tIdx] || `t=${state.tIdx}`;
    const stw = ctx.measureText(scanLbl).width + 14;
    roundedRect(scanTop[0] - stw / 2, scanTop[1] - 10, stw, 19, 6);
    ctx.fillStyle = '#fff5d1';
    ctx.fill();
    ctx.strokeStyle = '#d49200';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = '#6b4400';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(scanLbl, scanTop[0], scanTop[1]);
    ctx.restore();
  }

  selectCase(SCENARIOS[0].id);
  requestAnimationFrame(render);
})();

(() => {
  'use strict';

  const DATA = window.WEARABLE_3D_DATA;
  const canvas = document.getElementById('wa3d-canvas');
  if (!DATA || !canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const LAYERS = DATA.layers; // Bottom-to-top: [tier1_sensing, tier2_modeling, tier3_intervention, tier4_twin]
  const SCENARIOS = DATA.scenarios;

  const VIEWS = {
    iso: { yaw: -0.46, pitch: 0.36 },
    front: { yaw: 0.0, pitch: 0.14 },
    side: { yaw: -1.14, pitch: 0.30 },
    top: { yaw: -0.18, pitch: 1.20 },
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
    layout: 'pyramid',   // 'pyramid' | 'decks'
    layoutMorph: 0.0,    // 0 = 3D Pyramid, 1 = Expanded Decks
    yaw: VIEWS.iso.yaw,
    pitch: VIEWS.iso.pitch,
    targetYaw: VIEWS.iso.yaw,
    targetPitch: VIEWS.iso.pitch,
    zoom: 1.0,
    targetZoom: 1.0,
    explode: 0.72,
    targetExplode: 0.72,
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
    h: 520,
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
    camBtns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.cam === viewName)));
  }

  function updateReadout() {
    const c = currentCase();
    const s = c.series;
    const n = s.labels.length;
    const idx = Math.max(0, Math.min(n - 1, Math.round(state.tFloat)));
    state.tIdx = idx;
    if (timeInput) timeInput.value = String(idx);
    if (timeOut) timeOut.textContent = s.labels[idx] || `t=${idx}`;
    const ro1 = $('wa3d-ro-t1');
    const ro2 = $('wa3d-ro-t2');
    const ro3 = $('wa3d-ro-t3');
    const ro4 = $('wa3d-ro-t4');
    if (ro1) ro1.textContent = s.readoutT1[idx] || '—';
    if (ro2) ro2.textContent = s.readoutT2[idx] || '—';
    if (ro3) ro3.textContent = s.readoutT3[idx] || '—';
    if (ro4) ro4.textContent = s.readoutT4[idx] || '—';
  }

  function updateProofPanel() {
    const c = currentCase();
    const barsWrap = $('wa3d-proof-bars');
    const noteEl = $('wa3d-proof-note');
    if (barsWrap) {
      const stages = c.series.proofStages || [];
      barsWrap.innerHTML = stages
        .map((st) => {
          const pct = Math.round(st.score * 100);
          return `<div class="wa3d-proof-row" title="${escapeHtml(st.note)}"><span class="wa3d-proof-lbl">${escapeHtml(st.label)}</span><span class="wa3d-proof-track"><i style="width:${pct}%"></i></span><span class="wa3d-proof-pct">${pct}%</span></div>`;
        })
        .join('');
    }
    if (noteEl) {
      if (state.activeLayer && c.tierProof && c.tierProof[state.activeLayer]) {
        noteEl.textContent = c.tierProof[state.activeLayer];
      } else {
        noteEl.textContent = c.proofSummary || '';
      }
    }
  }

  function updateInspector() {
    const c = currentCase();
    const detail = $('wa3d-detail');
    const storyText = $('wa3d-story-text');
    if (!detail) return;
    if (!state.activeLayer) {
      detail.style.borderLeftColor = c.color;
      $('wa3d-detail-title').textContent = '4-Tier Overview';
      $('wa3d-detail-tag').textContent = `${c.counts.accepted} accepted · ${c.counts.signals} updates`;
      $('wa3d-detail-now').innerHTML =
        '<span class="wa3d-pill-lbl lbl-now">FRONTIER NOW</span> ' + escapeHtml(c.frontierNow);
      $('wa3d-detail-problem').innerHTML =
        '<span class="wa3d-pill-lbl lbl-prob">OPEN PROBLEM</span> ' + escapeHtml(c.openProblem);
      $('wa3d-detail-limit').innerHTML =
        '<span class="wa3d-pill-lbl lbl-warn">WATCH OUT</span> ' + escapeHtml(c.watchOut);
      if (storyText) storyText.textContent = c.overviewCue;
      $('wa3d-axis-note').textContent =
        'Drag to orbit · Click any pyramid tier · Base (T1 Sensing) → Apex (T4 Digital Twin & BCI)';
      updateProofPanel();
      return;
    }
    const ly = LAYERS.find((item) => item.id === state.activeLayer);
    if (!ly) return;
    detail.style.borderLeftColor = ly.color;
    $('wa3d-detail-title').textContent = `T${ly.index} · ${ly.name}`;
    $('wa3d-detail-tag').textContent = ly.atlasLabel;
    $('wa3d-detail-now').innerHTML =
      '<span class="wa3d-pill-lbl lbl-now">IN THIS CASE</span> ' + escapeHtml(c.layerNotes[ly.id] || ly.how);
    $('wa3d-detail-problem').innerHTML =
      '<span class="wa3d-pill-lbl lbl-prob">CORE QUESTION</span> ' + escapeHtml(ly.asks);
    $('wa3d-detail-limit').innerHTML =
      '<span class="wa3d-pill-lbl lbl-warn">WATCH OUT</span> ' + escapeHtml(c.layerLimits[ly.id] || '');
    if (storyText) storyText.textContent = ly.plainCue;
    $('wa3d-axis-note').textContent = `Focused Tier ${ly.index} (${ly.shortName}) · ${c.shortTitle}`;
    updateProofPanel();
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
          state.targetExplode = Math.max(state.targetExplode, 0.76);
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
    if (state.layout === 'decks') {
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
    const v = b.dataset.cam;
    if (v === 'reset') {
      state.userMoved = false;
      state.idleTime = 0;
      state.layout = 'pyramid';
      layoutBtns.forEach((btn) => btn.setAttribute('aria-pressed', String(btn.dataset.layout === 'pyramid')));
      state.targetYaw = VIEWS.iso.yaw;
      state.targetPitch = VIEWS.iso.pitch;
      state.targetZoom = 1.0;
      state.targetExplode = 0.72;
      if (explodeInput) explodeInput.value = '72';
      if (explodeOut) explodeOut.textContent = '72%';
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
      tourBtn.textContent = `Stop tour (1/${LAYERS.length})`;
      selectLayer(LAYERS[0].id, true);
    });
  }

  function currentDrift() {
    return (!state.activeLayer && !state.dragging && !state.userMoved && !motionPaused)
      ? Math.sin(state.idleTime * 0.45) * 0.045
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

  function pointInPoly(px, py, pts) {
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const xi = pts[i][0], yi = pts[i][1];
      const xj = pts[j][0], yj = pts[j][1];
      const intersect = ((yi > py) !== (yj > py)) && (px < ((xj - xi) * (py - yi)) / ((yj - yi) || 1e-6) + xi);
      if (intersect) inside = !inside;
    }
    return inside;
  }

  function pickLayer(mx, my) {
    for (let i = state.hitPolys.length - 1; i >= 0; i--) {
      if (pointInPoly(mx, my, state.hitPolys[i].pts)) return state.hitPolys[i].id;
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
      state.targetYaw = Math.max(-1.45, Math.min(1.45, state.targetYaw - dx * 0.0040));
      state.targetPitch = Math.max(0.05, Math.min(1.34, state.targetPitch + dy * 0.0035));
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
    state.h = Math.max(340, rect.height);
    state.dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(state.w * state.dpr);
    canvas.height = Math.round(state.h * state.dpr);
    ctx.setTransform(state.dpr, 0, 0, state.dpr, 0, 0);
  }
  window.addEventListener('resize', resize);
  if (typeof ResizeObserver !== 'undefined') {
    new ResizeObserver(() => requestAnimationFrame(resize)).observe(canvas.parentElement);
  }
  resize();

  if (typeof IntersectionObserver !== 'undefined') {
    new IntersectionObserver((entries) => {
      state.inView = entries[0].isIntersecting;
    }, { threshold: 0.02 }).observe(canvas);
  }

  function makeCamera(yaw, pitch, zoom, w, h) {
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const cp = Math.cos(pitch), sp = Math.sin(pitch);
    const fov = Math.min(w * (w < 540 ? 0.92 : 1.08), h * 1.24) * zoom;
    const dist = 8.15;
    const cx = w * (w < 540 ? 0.62 : 0.60);
    const cyScr = h * 0.56;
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

  // Pyramid frustum dimensions per tier (Base idx 0 -> Apex idx 3), smoothly morphing to wide decks
  function tierSpec(idx, morph) {
    const pyr = [
      { hxB: 2.34, hxT: 1.94, hzB: 0.96, hzT: 0.78, h: 0.34, apex: false },
      { hxB: 1.88, hxT: 1.48, hzB: 0.76, hzT: 0.60, h: 0.34, apex: false },
      { hxB: 1.42, hxT: 1.02, hzB: 0.58, hzT: 0.42, h: 0.34, apex: false },
      { hxB: 0.96, hxT: 0.00, hzB: 0.40, hzT: 0.00, h: 0.88, apex: true },
    ][idx];
    const deck = { hxB: 2.04, hxT: 2.00, hzB: 0.56, hzT: 0.54, h: 0.16, apex: false };
    const lerp = (a, b) => a + (b - a) * morph;
    return {
      hxB: lerp(pyr.hxB, deck.hxB),
      hxT: lerp(pyr.hxT, deck.hxT),
      hzB: lerp(pyr.hzB, deck.hzB),
      hzT: lerp(pyr.hzT, deck.hzT),
      h: lerp(pyr.h, deck.h),
      apexFactor: pyr.apex ? (1 - morph) : 0,
    };
  }

  function hexToRgba(hex, a) {
    const clean = hex.replace('#', '');
    const r = parseInt(clean.slice(0, 2), 16);
    const g = parseInt(clean.slice(2, 4), 16);
    const b = parseInt(clean.slice(4, 6), 16);
    return `rgba(${r}, ${g}, ${b}, ${a.toFixed(3)})`;
  }

  function drawTier(ly, idx, baseY, zShift, proj, c, alpha, isFocused, isHovered) {
    const g = tierSpec(idx, state.layoutMorph);
    const topY = baseY + g.h;
    const s = c.series;
    const n = s.labels.length;
    const tFrac = state.tIdx / Math.max(n - 1, 1);

    // Base quad corners (clockwise looking down)
    const b0 = proj(-g.hxB, baseY, zShift - g.hzB);
    const b1 = proj(g.hxB, baseY, zShift - g.hzB);
    const b2 = proj(g.hxB, baseY, zShift + g.hzB);
    const b3 = proj(-g.hxB, baseY, zShift + g.hzB);

    // Top quad corners (converge smoothly to a single apex point on Tier 4 in Pyramid mode)
    const t0 = proj(-g.hxT, topY, zShift - g.hzT);
    const t1 = proj(g.hxT, topY, zShift - g.hzT);
    const t2 = proj(g.hxT, topY, zShift + g.hzT);
    const t3 = proj(-g.hxT, topY, zShift + g.hzT);
    const apexPt = proj(0, topY, zShift);

    state.hitPolys.push({ id: ly.id, pts: [b0, b1, b2, b3] });
    if (g.apexFactor > 0.35) {
      state.hitPolys.push({ id: ly.id, pts: [b3, b2, apexPt] });
      state.hitPolys.push({ id: ly.id, pts: [b2, b1, apexPt] });
    } else {
      state.hitPolys.push({ id: ly.id, pts: [t0, t1, t2, t3] });
    }

    ctx.save();
    ctx.globalAlpha = alpha;

    // Soft floating drop shadow under the tier base
    const shOff = 0.08;
    poly([
      proj(-g.hxB, baseY - shOff, zShift - g.hzB),
      proj(g.hxB, baseY - shOff, zShift - g.hzB),
      proj(g.hxB, baseY - shOff, zShift + g.hzB),
      proj(-g.hxB, baseY - shOff, zShift + g.hzB),
    ]);
    ctx.fillStyle = isFocused ? 'rgba(24, 30, 59, 0.10)' : 'rgba(24, 30, 59, 0.04)';
    ctx.fill();

    // Back sloped pyramid walls (drawn behind the internal data visuals for realistic glass enclosure)
    const backWalls = g.apexFactor > 0.6
      ? [[b0, b1, apexPt], [b0, b3, apexPt]]
      : [[b0, b1, t1, t0], [b0, b3, t3, t0]];
    backWalls.forEach((wall) => {
      poly(wall);
      ctx.fillStyle = hexToRgba(ly.color, isFocused ? 0.12 : 0.08);
      ctx.fill();
      ctx.lineWidth = 0.9;
      ctx.strokeStyle = hexToRgba(ly.color, 0.25);
      ctx.stroke();
    });

    // Base glass floor deck
    poly([b0, b1, b2, b3]);
    ctx.fillStyle = isFocused ? 'rgba(255, 255, 255, 0.96)' : ly.tint;
    ctx.fill();
    ctx.lineWidth = isFocused ? 2.2 : (isHovered ? 1.7 : 1.15);
    ctx.strokeStyle = isFocused || isHovered ? ly.color : ly.border;
    ctx.stroke();

    // Crisp leading edge accent trim along front base edge
    ctx.beginPath();
    ctx.moveTo(b3[0], b3[1]);
    ctx.lineTo(b2[0], b2[1]);
    ctx.lineWidth = isFocused ? 3.4 : 2.1;
    ctx.strokeStyle = ly.color;
    ctx.globalAlpha = alpha * (isFocused ? 0.98 : 0.62);
    ctx.stroke();
    ctx.globalAlpha = alpha;

    // Fine internal measurement grid on the tier floor
    ctx.strokeStyle = 'rgba(24, 30, 59, 0.055)';
    ctx.lineWidth = 0.8;
    for (let k = 1; k < 6; k++) {
      const gx = -g.hxB + (k / 6) * 2 * g.hxB;
      const pA = proj(gx, baseY, zShift - g.hzB);
      const pB = proj(gx, baseY, zShift + g.hzB);
      ctx.beginPath();
      ctx.moveTo(pA[0], pA[1]);
      ctx.lineTo(pB[0], pB[1]);
      ctx.stroke();
    }

    // Active horizontal coordinates scaled smoothly to this tier's exact width
    const innerX = Math.max(0.55, g.hxB * 0.86);
    const innerZ = Math.max(0.18, g.hzB * 0.68);
    const xAt = (i, total) => -innerX + (i / Math.max(total - 1, 1)) * (2 * innerX);
    const scanX = -innerX + tFrac * (2 * innerX);

    // Synchronized vertical golden time-slice line across the floor
    const slA = proj(scanX, baseY, zShift - g.hzB * 0.92);
    const slB = proj(scanX, baseY, zShift + g.hzB * 0.92);
    ctx.beginPath();
    ctx.moveTo(slA[0], slA[1]);
    ctx.lineTo(slB[0], slB[1]);
    ctx.strokeStyle = 'rgba(212, 146, 0, 0.72)';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // =========================================================================
    // BESPOKE 3D DATA VISUALIZATION PER PYRAMID TIER
    // =========================================================================
    if (ly.id === 'tier1_sensing') {
      // TIER 1 (BASE): Dual raw biosignal waveforms + statistical artifact/spectrum bars along back lane
      const zNoise = zShift - innerZ * 0.72;
      const zA = zShift - innerZ * 0.14;
      const zB = zShift + innerZ * 0.46;
      const yLift = baseY + 0.18;
      const amp = 0.22;

      // Subtle statistical distribution / contact-pressure spectrum bars along back rim
      const nBars = 14;
      for (let i = 0; i < nBars; i++) {
        const bx = xAt(i, nBars);
        const hBar = 0.05 + 0.16 * (0.4 + 0.6 * Math.abs(s.rawA[Math.min(n - 1, Math.floor((i / nBars) * n))]));
        const p0 = proj(bx, baseY, zNoise);
        const p1 = proj(bx, baseY + hBar, zNoise);
        ctx.beginPath();
        ctx.moveTo(p0[0], p0[1]);
        ctx.lineTo(p1[0], p1[1]);
        ctx.strokeStyle = 'rgba(8, 127, 140, 0.36)';
        ctx.lineWidth = 3.2;
        ctx.stroke();
      }

      const ptsA = s.rawA.map((v, i) => proj(xAt(i, s.rawA.length), yLift + v * amp, zA));
      const ptsB = s.rawB.map((v, i) => proj(xAt(i, s.rawB.length), yLift + v * amp, zB));
      const baseA = s.rawA.map((_, i) => proj(xAt(i, s.rawA.length), baseY, zA));
      const baseB = s.rawB.map((_, i) => proj(xAt(i, s.rawB.length), baseY, zB));

      ctx.beginPath();
      ptsA.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = baseA.length - 1; i >= 0; i--) ctx.lineTo(baseA[i][0], baseA[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(8, 127, 140, 0.16)';
      ctx.fill();

      ctx.beginPath();
      ptsB.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = baseB.length - 1; i >= 0; i--) ctx.lineTo(baseB[i][0], baseB[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(64, 83, 156, 0.15)';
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
      ctx.strokeStyle = '#40539c';
      ctx.lineWidth = 2.15;
      ctx.stroke();

      const bi = Math.min(ptsA.length - 1, state.tIdx);
      [[ptsA[bi], '#087f8c'], [ptsB[bi], '#40539c']].forEach(([pt, col]) => {
        ctx.beginPath();
        ctx.arc(pt[0], pt[1], 4.4, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
        ctx.lineWidth = 2.3;
        ctx.strokeStyle = col;
        ctx.stroke();
      });
    } else if (ly.id === 'tier2_modeling') {
      // TIER 2 (UNIFIED BIOMARKER EXTRACTION & MODELING):
      // Back lane = learned model feature/token bars; Front lane = calibrated biomarker health-score curve + uncertainty band!
      const zFeat = zShift - innerZ * 0.48;
      const zBio = zShift + innerZ * 0.24;
      const nb = s.tokensA.length;
      const bw = Math.min(0.045, innerX / (nb * 1.4));

      for (let i = 0; i < nb; i++) {
        const x = xAt(i, nb);
        const hA = Math.max(0.04, s.tokensA[i] * 0.34);
        poly([
          proj(x - bw, baseY, zFeat),
          proj(x + bw, baseY, zFeat),
          proj(x + bw, baseY + hA, zFeat),
          proj(x - bw, baseY + hA, zFeat),
        ]);
        ctx.fillStyle = i % 2 === 0 ? 'rgba(64, 83, 156, 0.72)' : 'rgba(8, 127, 140, 0.65)';
        ctx.fill();

        // Cross-modal representation arches linking embeddings forward into the biomarker curve
        if (i % 4 === 1) {
          const bIdx = Math.min(s.measure.length - 1, Math.round((i / (nb - 1)) * (s.measure.length - 1)));
          const pA = proj(x, baseY + hA, zFeat);
          const pM = proj(x, baseY + Math.max(hA, s.measure[bIdx] * 0.42) + 0.14, (zFeat + zBio) * 0.5);
          const pB = proj(x, baseY + s.measure[bIdx] * 0.42, zBio);
          ctx.beginPath();
          ctx.moveTo(pA[0], pA[1]);
          ctx.quadraticCurveTo(pM[0], pM[1], pB[0], pB[1]);
          ctx.strokeStyle = 'rgba(64, 83, 156, 0.36)';
          ctx.lineWidth = 1.15;
          ctx.stroke();
        }
      }

      // Biomarker / Health-Score trajectory with uncertainty envelope
      const mAmp = 0.42;
      const hiPts = s.measure.map((v, i) => proj(xAt(i, s.measure.length), baseY + Math.min(1, v + s.measureBand[i]) * mAmp, zBio));
      const loPts = s.measure.map((v, i) => proj(xAt(i, s.measure.length), baseY + Math.max(0.03, v - s.measureBand[i]) * mAmp, zBio));
      const midPts = s.measure.map((v, i) => proj(xAt(i, s.measure.length), baseY + v * mAmp, zBio));

      ctx.beginPath();
      hiPts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = loPts.length - 1; i >= 0; i--) ctx.lineTo(loPts[i][0], loPts[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(64, 83, 156, 0.20)';
      ctx.fill();

      ctx.beginPath();
      midPts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#33489c';
      ctx.lineWidth = 2.75;
      ctx.stroke();

      const mi = Math.min(midPts.length - 1, state.tIdx);
      ctx.beginPath();
      ctx.arc(midPts[mi][0], midPts[mi][1], 4.8, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff';
      ctx.fill();
      ctx.lineWidth = 2.4;
      ctx.strokeStyle = '#33489c';
      ctx.stroke();
    } else if (ly.id === 'tier3_intervention') {
      // TIER 3 (UNIFIED CAUSAL & INTERVENTION EXPERIMENTS):
      // Diverging Factual vs Counterfactual (What-if Δ) curves + randomized intervention trigger beacons
      const cAmp = 0.44;
      const zFact = zShift - innerZ * 0.34;
      const zCf = zShift + innerZ * 0.34;
      const ptsF = s.factual.map((v, i) => proj(xAt(i, s.factual.length), baseY + v * cAmp, zFact));
      const ptsCF = s.counterfactual.map((v, i) => proj(xAt(i, s.counterfactual.length), baseY + v * cAmp, zCf));

      ctx.beginPath();
      ptsF.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = ptsCF.length - 1; i >= 0; i--) ctx.lineTo(ptsCF[i][0], ptsCF[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(98, 84, 196, 0.18)';
      ctx.fill();

      for (let i = 0; i < ptsF.length; i += 5) {
        if (Math.abs(s.counterfactual[i] - s.factual[i]) < 0.04) continue;
        ctx.beginPath();
        ctx.moveTo(ptsF[i][0], ptsF[i][1]);
        ctx.lineTo(ptsCF[i][0], ptsCF[i][1]);
        ctx.strokeStyle = 'rgba(98, 84, 196, 0.42)';
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }

      // Factual no-action baseline (dashed warm amber)
      ctx.beginPath();
      ctx.setLineDash([5, 4]);
      ptsF.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#b97936';
      ctx.lineWidth = 2.3;
      ctx.stroke();
      ctx.setLineDash([]);

      // Counterfactual intervention trajectory (solid royal indigo)
      ctx.beginPath();
      ptsCF.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#6254c4';
      ctx.lineWidth = 2.9;
      ctx.stroke();

      // Adaptive intervention decision beacons rising from the tier deck
      (s.actionPulses || []).forEach((pi) => {
        const idxSafe = Math.min(s.counterfactual.length - 1, Math.max(0, pi));
        const px = xAt(idxSafe, s.counterfactual.length);
        const topBeaconY = baseY + Math.max(s.counterfactual[idxSafe], s.factual[idxSafe]) * cAmp + 0.12;
        const p0 = proj(px, baseY, zCf);
        const p1 = proj(px, topBeaconY, zCf);
        ctx.beginPath();
        ctx.moveTo(p0[0], p0[1]);
        ctx.lineTo(p1[0], p1[1]);
        ctx.strokeStyle = '#6254c4';
        ctx.lineWidth = 2.0;
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(p1[0], p1[1], 4.0, 0, Math.PI * 2);
        ctx.fillStyle = '#6254c4';
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = '#ffffff';
        ctx.stroke();
      });

      const ci = Math.min(ptsF.length - 1, state.tIdx);
      [[ptsF[ci], '#b97936'], [ptsCF[ci], '#6254c4']].forEach(([pt, col]) => {
        ctx.beginPath();
        ctx.arc(pt[0], pt[1], 4.3, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
        ctx.lineWidth = 2.2;
        ctx.strokeStyle = col;
        ctx.stroke();
      });

      // Dynamic collision-free counterfactual pills with frosted white backing
      if ((isFocused || state.w >= 600) && state.w >= 460) {
        const endCF = ptsCF[ptsCF.length - 1];
        const endF = ptsF[ptsF.length - 1];
        const cfIsHigher = endCF[1] <= endF[1];
        let yCF = cfIsHigher ? endCF[1] - 14 : endCF[1] + 18;
        let yF = cfIsHigher ? endF[1] + 18 : endF[1] - 14;
        if (Math.abs(yCF - yF) < 22) {
          if (cfIsHigher) {
            yCF = Math.min(endCF[1], endF[1]) - 14;
            yF = yCF + 24;
          } else {
            yF = Math.min(endCF[1], endF[1]) - 14;
            yCF = yF + 24;
          }
        }
        const drawCalloutPill = (txt, anchorX, cy, textCol, borderCol) => {
          ctx.font = '600 9.5px "DM Mono", monospace';
          const tw = ctx.measureText(txt).width;
          const pw = tw + 12;
          const ph = 17;
          const px = Math.max(8, Math.min(state.w - pw - 8, anchorX - pw + 26));
          const py = cy - ph / 2;
          roundedRect(px, py, pw, ph, 5);
          ctx.fillStyle = 'rgba(255, 255, 255, 0.94)';
          ctx.fill();
          ctx.lineWidth = 1;
          ctx.strokeStyle = borderCol;
          ctx.stroke();
          ctx.fillStyle = textCol;
          ctx.textAlign = 'left';
          ctx.textBaseline = 'middle';
          ctx.fillText(txt, px + 6, cy + 0.5);
        };
        drawCalloutPill(c.counterfactualLabel || 'With action (Δ)', endCF[0], yCF, '#3f319e', 'rgba(98, 84, 196, 0.45)');
        if (isFocused) {
          drawCalloutPill(c.factualLabel || 'No action', endF[0], yF, '#8c5319', 'rgba(185, 121, 54, 0.45)');
        }
      }
    } else if (ly.id === 'tier4_twin') {
      // TIER 4 (APEX — FULL PERSONAL DIGITAL TWIN, BRAIN TWIN & BCI / MR):
      // Closed-loop twin state-sync curve + glowing neural/BCI adaptation ring + pinnacle apex crystal core!
      const tAmp = 0.34;
      const pts = s.twinSync.map((v, i) => proj(xAt(i, s.twinSync.length), baseY + v * tAmp, zShift));
      const basePts = s.twinSync.map((_, i) => proj(xAt(i, s.twinSync.length), baseY, zShift));

      ctx.beginPath();
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = basePts.length - 1; i >= 0; i--) ctx.lineTo(basePts[i][0], basePts[i][1]);
      ctx.closePath();
      ctx.fillStyle = 'rgba(131, 115, 189, 0.22)';
      ctx.fill();

      ctx.beginPath();
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = '#7658ca';
      ctx.lineWidth = 2.6;
      ctx.stroke();

      // Closed-loop neural / BCI & MR orbiting feedback ring inside the apex crystal
      const ringY = baseY + g.h * 0.48;
      const ringRx = Math.max(0.32, g.hxB * 0.50);
      const ringRz = Math.max(0.18, g.hzB * 0.52);
      ctx.beginPath();
      for (let k = 0; k <= 36; k++) {
        const a = (k / 36) * Math.PI * 2;
        const p = proj(Math.cos(a) * ringRx, ringY + Math.sin(a * 2 + state.idleTime * 2) * 0.03, zShift + Math.sin(a) * ringRz);
        if (k === 0) ctx.moveTo(p[0], p[1]);
        else ctx.lineTo(p[0], p[1]);
      }
      ctx.strokeStyle = 'rgba(118, 88, 202, 0.72)';
      ctx.lineWidth = 1.65;
      ctx.stroke();

      // Orbiting twin-recalibration beacons
      const orbA = state.idleTime * 1.4 + tFrac * Math.PI * 2;
      [0, Math.PI].forEach((off) => {
        const op = proj(Math.cos(orbA + off) * ringRx, ringY, zShift + Math.sin(orbA + off) * ringRz);
        ctx.beginPath();
        ctx.arc(op[0], op[1], 3.8, 0, Math.PI * 2);
        ctx.fillStyle = '#ffffff';
        ctx.fill();
        ctx.lineWidth = 2.0;
        ctx.strokeStyle = '#7658ca';
        ctx.stroke();
      });
    }

    // Front translucent glass pyramid walls (drawn over the interior data for sleek crystal depth!)
    if (g.apexFactor > 0.45) {
      // Pointed 4-sided crystal apex enclosure
      [[b3, b2, apexPt], [b2, b1, apexPt]].forEach((tri, si) => {
        poly(tri);
        ctx.fillStyle = hexToRgba(ly.color, isFocused ? (si === 0 ? 0.16 : 0.10) : (si === 0 ? 0.11 : 0.07));
        ctx.fill();
        ctx.lineWidth = isFocused ? 1.7 : 1.15;
        ctx.strokeStyle = hexToRgba(ly.color, isFocused ? 0.85 : 0.56);
        ctx.stroke();
      });

      // Glowing pinnacle crystal star at the very top of the pyramid!
      const pulse = 1 + Math.sin(state.idleTime * 2.6) * 0.14;
      const aura = ctx.createRadialGradient(apexPt[0], apexPt[1], 1, apexPt[0], apexPt[1], 19 * pulse);
      aura.addColorStop(0, 'rgba(255, 255, 255, 0.95)');
      aura.addColorStop(0.35, 'rgba(131, 115, 189, 0.52)');
      aura.addColorStop(1, 'rgba(131, 115, 189, 0)');
      ctx.beginPath();
      ctx.arc(apexPt[0], apexPt[1], 19 * pulse, 0, Math.PI * 2);
      ctx.fillStyle = aura;
      ctx.fill();

      ctx.beginPath();
      ctx.arc(apexPt[0], apexPt[1], 4.0, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff';
      ctx.fill();
      ctx.lineWidth = 1.8;
      ctx.strokeStyle = '#7658ca';
      ctx.stroke();
    } else {
      // Subtle translucent sloped frustum rim edges on Tiers 1..3
      const frontWalls = [[b3, b2, t2, t3], [b2, b1, t1, t2]];
      frontWalls.forEach((wall, si) => {
        poly(wall);
        ctx.fillStyle = hexToRgba(ly.color, isFocused ? (si === 0 ? 0.075 : 0.045) : (si === 0 ? 0.045 : 0.025));
        ctx.fill();
        ctx.lineWidth = isFocused ? 1.3 : 0.85;
        ctx.strokeStyle = hexToRgba(ly.color, isFocused ? 0.58 : 0.30);
        ctx.stroke();
      });

      // Subtle top glass rim outline
      poly([t0, t1, t2, t3]);
      ctx.lineWidth = isFocused ? 1.25 : 0.75;
      ctx.strokeStyle = hexToRgba(ly.color, isFocused ? 0.45 : 0.22);
      ctx.stroke();
    }

    // Crisp left-edge floating 3D tier pill label
    if (state.explode > 0.14 || isFocused) {
      const compact = state.w < 580;
      const shortMobile = {
        tier1_sensing: 'T1 · Sensing',
        tier2_modeling: 'T2 · Biomarker',
        tier3_intervention: 'T3 · Causal',
        tier4_twin: 'T4 · Twin/BCI',
      };
      const anchorX = -Math.max(g.hxB, 1.55) - (compact ? 0.26 : 0.34);
      const anchorY = baseY + (g.apexFactor > 0.5 ? 0.30 : 0.16);
      const anchor = proj(anchorX, anchorY, zShift + 0.06);
      const labelText = compact
        ? (shortMobile[ly.id] || `T${ly.index}`)
        : `T${ly.index} · ${ly.shortName}`;

      ctx.font = (isFocused ? '700 ' : '600 ') + (compact ? '10px' : '11.5px') + ' "DM Sans", system-ui, sans-serif';
      const tw = ctx.measureText(labelText).width;
      const pw = tw + (compact ? 13 : 18);
      const ph = compact ? 20 : 24;
      const px = Math.max(8, Math.min(state.w - pw - 8, anchor[0] - pw));
      const py = anchor[1] - ph / 2;

      const edgePt = proj(-g.hxB, baseY + 0.06, zShift + 0.06);
      ctx.beginPath();
      ctx.moveTo(px + pw, anchor[1]);
      ctx.lineTo(edgePt[0], edgePt[1]);
      ctx.strokeStyle = isFocused ? ly.color : 'rgba(24, 30, 59, 0.24)';
      ctx.lineWidth = isFocused ? 1.5 : 1.0;
      ctx.stroke();

      roundedRect(px, py, pw, ph, 8);
      ctx.fillStyle = isFocused ? ly.color : 'rgba(255, 255, 255, 0.96)';
      ctx.fill();
      ctx.lineWidth = 1.25;
      ctx.strokeStyle = isFocused ? ly.color : ly.border;
      ctx.stroke();

      ctx.fillStyle = isFocused ? '#ffffff' : '#181e3b';
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillText(labelText, px + (compact ? 6.5 : 9), py + ph / 2 + 0.5);

      state.hitPolys.push({
        id: ly.id,
        pts: [[px, py], [px + pw, py], [px + pw, py + ph], [px, py + ph]],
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
      if (state.tourTimer >= 3.6) {
        state.tourTimer = 0;
        state.tourStep = (state.tourStep + 1) % LAYERS.length;
        if (tourBtn) tourBtn.textContent = `Stop tour (${state.tourStep + 1}/${LAYERS.length})`;
        selectLayer(LAYERS[state.tourStep].id, true);
      }
    }

    if (!motionPaused) {
      state.idleTime += dt;
    }
    const driftYaw = currentDrift();

    const wantMorph = state.layout === 'decks' ? 1.0 : 0.0;
    state.layoutMorph += (wantMorph - state.layoutMorph) * ease;
    state.yaw += (state.targetYaw - state.yaw) * ease;
    state.pitch += (state.targetPitch - state.pitch) * ease;
    state.zoom += (state.targetZoom - state.zoom) * ease;
    state.explode += (state.targetExplode - state.explode) * ease;

    for (let i = 0; i < LAYERS.length; i++) {
      const ly = LAYERS[i];
      const want = !state.activeLayer ? 1.0 : (state.activeLayer === ly.id ? 1.0 : 0.18);
      state.alphas[i] += (want - state.alphas[i]) * ease;
    }

    ctx.clearRect(0, 0, state.w, state.h);

    const proj = makeCamera(state.yaw + driftYaw, state.pitch, state.zoom, state.w, state.h);

    // Tier vertical layout: Tier 1 (idx 0) at bottom base -> Tier 4 (idx 3) at top apex!
    const gap = 0.40 + state.explode * 0.72;
    const baseY0 = -1.46 - state.explode * 0.30;
    const yFor = (idx) => baseY0 + idx * gap;
    const zFor = (idx) => (1.5 - idx) * 0.34 * state.layoutMorph;

    // Subtle 3D Pyramid Diagonal Guide Rays from Tier 1 base corners converging toward the Apex!
    const gBase = tierSpec(0, state.layoutMorph);
    const gApex = tierSpec(3, state.layoutMorph);
    const apexY = yFor(3) + gApex.h;
    const apexCenter = proj(0, apexY, zFor(3));

    ctx.save();
    ctx.setLineDash([3, 5]);
    ctx.strokeStyle = 'rgba(64, 83, 156, 0.18)';
    ctx.lineWidth = 1.05;
    [
      [-gBase.hxB, -gBase.hzB],
      [gBase.hxB, -gBase.hzB],
      [gBase.hxB, gBase.hzB],
      [-gBase.hxB, gBase.hzB],
    ].forEach(([cx, cz]) => {
      const pBot = proj(cx, yFor(0), zFor(0) + cz);
      const pTop = state.layoutMorph > 0.65
        ? proj(cx, apexY, zFor(3) + cz)
        : apexCenter;
      ctx.beginPath();
      ctx.moveTo(pBot[0], pBot[1]);
      ctx.lineTo(pTop[0], pTop[1]);
      ctx.stroke();
    });
    ctx.setLineDash([]);

    // Ascending luminous flow beads moving up the pyramid spine (T1 -> T2 -> T3 -> T4)
    if (!motionPaused) {
      for (let k = 0; k < 10; k++) {
        const prog = ((k / 10) + state.idleTime * 0.16) % 1;
        const corner = k % 4;
        const sgn = [[-1, -1], [1, -1], [1, 1], [-1, 1]][corner];
        const rx = sgn[0] * gBase.hxB * (1 - prog * (1 - state.layoutMorph * 0.92));
        const rz = sgn[1] * gBase.hzB * (1 - prog * (1 - state.layoutMorph * 0.92));
        const py = yFor(0) + prog * (apexY - yFor(0));
        const pz = zFor(0) + prog * (zFor(3) - zFor(0)) + rz;
        const pt = proj(rx, py, pz);
        const col = prog < 0.30 ? '#087f8c' : (prog < 0.58 ? '#40539c' : (prog < 0.82 ? '#6254c4' : '#8373bd'));
        ctx.globalAlpha = 0.72 * Math.sin(prog * Math.PI);
        ctx.beginPath();
        ctx.arc(pt[0], pt[1], 2.5, 0, Math.PI * 2);
        ctx.fillStyle = col;
        ctx.fill();
      }
    }
    ctx.restore();

    // Sort the 4 pyramid tiers back-to-front by camera depth (with slight vertical bias so bottom-to-top stacking reads cleanly)
    const order = LAYERS.map((ly, idx) => ({
      ly,
      idx,
      baseY: yFor(idx),
      zShift: zFor(idx),
      depth: proj(0, yFor(idx) + 0.15, zFor(idx))[2] + idx * 0.04,
    })).sort((a, b) => a.depth - b.depth);

    state.hitPolys = [];
    order.forEach(({ ly, idx, baseY, zShift }) => {
      drawTier(ly, idx, baseY, zShift, proj, c, state.alphas[idx], state.activeLayer === ly.id, state.hoverLayer === ly.id);
    });

    // Floating event-slice timestamp badge above the pyramid apex
    ctx.save();
    ctx.font = '600 10.5px "DM Mono", monospace';
    const badgePt = proj(0, apexY + 0.34, zFor(3));
    const scanLbl = `Slice ${s.labels[state.tIdx] || 't=' + state.tIdx}`;
    const stw = ctx.measureText(scanLbl).width + 16;
    roundedRect(badgePt[0] - stw / 2, Math.max(8, badgePt[1] - 10), stw, 20, 7);
    ctx.fillStyle = '#fff6d8';
    ctx.fill();
    ctx.strokeStyle = '#d49200';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = '#6b4400';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(scanLbl, badgePt[0], Math.max(8, badgePt[1] - 10) + 10);
    ctx.restore();
  }

  selectCase(SCENARIOS[0].id);
  requestAnimationFrame(render);
})();

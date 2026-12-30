(() => {
  'use strict';

  const DATA = window.WEARABLE_3D_DATA;
  const canvas = document.getElementById('wa3d-history-canvas');
  if (!DATA || !DATA.strata || !canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const STRATA = DATA.strata;
  const ROUTES = STRATA.routes;
  const BINS = STRATA.bins;

  const VIEWS = {
    iso: { yaw: -0.56, pitch: 0.44 },
    front: { yaw: 0.0, pitch: 0.12 },
    top: { yaw: -0.15, pitch: 1.24 },
  };

  const state = {
    activeRoute: 'all',
    binIdx: BINS.length - 1,
    yaw: VIEWS.iso.yaw,
    pitch: VIEWS.iso.pitch,
    targetYaw: VIEWS.iso.yaw,
    targetPitch: VIEWS.iso.pitch,
    dragging: false,
    lastX: 0,
    lastY: 0,
    w: 760,
    h: 410,
    dpr: 1,
  };

  const filterBtns = Array.from(document.querySelectorAll('.wa3d-strata-btn'));
  const camBtns = Array.from(document.querySelectorAll('.wa3d-hcam-btn'));
  const binSlider = document.getElementById('wa3d-bin-slider');
  const binOut = document.getElementById('wa3d-bin-out');
  const readout = document.getElementById('wa3d-history-readout');

  const maxCount = Math.max(
    1,
    ...ROUTES.flatMap((r) => r.bins.map((b) => b.primary + b.related * 0.35))
  );

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (ch) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    }[ch]));
  }

  function updateReadout() {
    if (binOut) binOut.textContent = BINS[state.binIdx] || '';
    if (!readout) return;
    readout.innerHTML = ROUTES.map((r) => {
      const cell = r.bins[state.binIdx] || { primary: 0, related: 0 };
      const rel = cell.related > 0 ? `+${cell.related} cross-linked` : 'primary only';
      return `<a class="wa3d-hcard" href="${escapeHtml(r.href)}#column-tree" style="--route-color:${r.color}">`
        + `<span>${escapeHtml(r.shortLabel)}</span>`
        + `<strong>${cell.primary}</strong>`
        + `<small>${escapeHtml(rel)}</small>`
        + `</a>`;
    }).join('');
  }

  filterBtns.forEach((b) => b.addEventListener('click', () => {
    state.activeRoute = b.dataset.route || 'all';
    filterBtns.forEach((btn) => btn.setAttribute('aria-pressed', String(btn.dataset.route === state.activeRoute)));
  }));

  camBtns.forEach((b) => b.addEventListener('click', () => {
    const v = b.dataset.hview;
    if (v === 'reset') {
      state.activeRoute = 'all';
      filterBtns.forEach((btn) => btn.setAttribute('aria-pressed', String(btn.dataset.route === 'all')));
      state.targetYaw = VIEWS.iso.yaw;
      state.targetPitch = VIEWS.iso.pitch;
      camBtns.forEach((btn) => btn.setAttribute('aria-pressed', String(btn.dataset.hview === 'iso')));
      return;
    }
    if (VIEWS[v]) {
      state.targetYaw = VIEWS[v].yaw;
      state.targetPitch = VIEWS[v].pitch;
      camBtns.forEach((btn) => btn.setAttribute('aria-pressed', String(btn.dataset.hview === v)));
    }
  }));

  if (binSlider) {
    binSlider.addEventListener('input', () => {
      state.binIdx = Number(binSlider.value);
      updateReadout();
    });
  }

  canvas.addEventListener('pointerdown', (e) => {
    if (typeof canvas.setPointerCapture === 'function') canvas.setPointerCapture(e.pointerId);
    state.dragging = true;
    state.lastX = e.clientX;
    state.lastY = e.clientY;
    canvas.classList.add('dragging');
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!state.dragging) return;
    const dx = Math.max(-50, Math.min(50, e.clientX - state.lastX));
    const dy = Math.max(-50, Math.min(50, e.clientY - state.lastY));
    state.lastX = e.clientX;
    state.lastY = e.clientY;
    state.targetYaw = Math.max(-1.42, Math.min(1.42, state.targetYaw - dx * 0.0042));
    state.targetPitch = Math.max(0.06, Math.min(1.34, state.targetPitch + dy * 0.0038));
    camBtns.forEach((btn) => btn.setAttribute('aria-pressed', 'false'));
  });
  const endDrag = () => {
    state.dragging = false;
    canvas.classList.remove('dragging');
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  function resize() {
    const rect = canvas.parentElement.getBoundingClientRect();
    state.w = Math.max(280, rect.width);
    state.h = Math.max(280, rect.height);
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

  function makeProj(yaw, pitch) {
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const cp = Math.cos(pitch), sp = Math.sin(pitch);
    const compact = state.w < 560;
    const fov = Math.min(state.w * (compact ? 0.78 : 0.82), state.h * 1.34);
    const dist = 7.7;
    const cx = state.w * (compact ? 0.56 : 0.54);
    const cyScr = state.h * (compact ? 0.45 : 0.47);
    return (x, y, z) => {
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

  function render() {
    requestAnimationFrame(render);
    state.yaw += (state.targetYaw - state.yaw) * 0.14;
    state.pitch += (state.targetPitch - state.pitch) * 0.14;

    ctx.clearRect(0, 0, state.w, state.h);
    const proj = makeProj(state.yaw, state.pitch);

    const halfX = 2.35;
    const halfZ = 1.15;
    const baseY = -0.68;
    const xAt = (i) => -halfX + (i / Math.max(BINS.length - 1, 1)) * (2 * halfX);
    const zFor = (rIdx) => -halfZ + 0.25 + (rIdx / Math.max(ROUTES.length - 1, 1)) * (2 * halfZ - 0.50);

    // Base glass floor grid
    poly([
      proj(-halfX - 0.12, baseY, -halfZ - 0.14),
      proj(halfX + 0.12, baseY, -halfZ - 0.14),
      proj(halfX + 0.12, baseY, halfZ + 0.14),
      proj(-halfX - 0.12, baseY, halfZ + 0.14),
    ]);
    ctx.fillStyle = 'rgba(255, 255, 255, 0.86)';
    ctx.fill();
    ctx.strokeStyle = '#d5deee';
    ctx.lineWidth = 1.1;
    ctx.stroke();

    // Year gridlines & non-overlapping tick labels
    const compact = state.w < 560;
    const baseTicks = compact
      ? [0, 5, 9, BINS.length - 1]
      : [0, 2, 5, 8, 10, BINS.length - 1];
    const showTick = new Set();
    baseTicks.forEach((idx) => {
      if (idx >= 0 && idx < BINS.length && Math.abs(idx - state.binIdx) >= (compact ? 2 : 1)) {
        showTick.add(idx);
      }
    });
    showTick.add(state.binIdx);

    ctx.strokeStyle = 'rgba(24, 30, 59, 0.07)';
    ctx.lineWidth = 0.8;
    BINS.forEach((lbl, i) => {
      const gx = xAt(i);
      const a = proj(gx, baseY, -halfZ);
      const b = proj(gx, baseY, halfZ);
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      ctx.lineTo(b[0], b[1]);
      ctx.stroke();

      if (showTick.has(i)) {
        const tp = proj(gx, baseY - 0.04, halfZ + 0.26);
        const text = compact && lbl.includes('–') ? '≤09' : lbl.replace('–', '-');
        ctx.font = (i === state.binIdx ? '700 ' : '500 ') + (compact ? '9.5px' : '10px') + ' "DM Mono", monospace';
        ctx.fillStyle = i === state.binIdx ? '#181e3b' : '#5e6d88';
        ctx.textAlign = 'center';
        ctx.fillText(text, Math.max(24, Math.min(state.w - 24, tp[0])), Math.min(state.h - 46, tp[1]));
      }
    });

    // Selected publication period vertical slice
    const sx = xAt(state.binIdx);
    poly([
      proj(sx, baseY, -halfZ - 0.08),
      proj(sx, baseY, halfZ + 0.08),
      proj(sx, baseY + 1.55, halfZ + 0.08),
      proj(sx, baseY + 1.55, -halfZ - 0.08),
    ]);
    ctx.fillStyle = 'rgba(245, 179, 25, 0.09)';
    ctx.fill();
    ctx.strokeStyle = 'rgba(201, 134, 0, 0.42)';
    ctx.lineWidth = 1.1;
    ctx.stroke();

    // Sort 4 column strata back-to-front
    const order = ROUTES.map((r, rIdx) => ({
      r,
      rIdx,
      z: zFor(rIdx),
      depth: proj(0, baseY, zFor(rIdx))[2],
    })).sort((a, b) => a.depth - b.depth);

    order.forEach(({ r, z }) => {
      const focused = state.activeRoute === 'all' || state.activeRoute === r.id;
      ctx.save();
      ctx.globalAlpha = focused ? 1.0 : 0.16;

      const topPts = [];
      const botPts = [];
      r.bins.forEach((cell, i) => {
        const score = cell.primary + cell.related * 0.35;
        const hVal = score > 0 ? 0.09 + Math.pow(score / maxCount, 0.72) * 1.38 : 0.02;
        topPts.push(proj(xAt(i), baseY + hVal, z));
        botPts.push(proj(xAt(i), baseY, z));
      });

      // Extruded translucent ribbon wall
      ctx.beginPath();
      topPts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      for (let i = botPts.length - 1; i >= 0; i--) ctx.lineTo(botPts[i][0], botPts[i][1]);
      ctx.closePath();
      ctx.fillStyle = r.color + '33';
      ctx.fill();

      // Top ridge line
      ctx.beginPath();
      topPts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.strokeStyle = r.color;
      ctx.lineWidth = focused ? 2.8 : 1.6;
      ctx.lineJoin = 'round';
      ctx.stroke();

      // Active bin node + count badge
      const pNode = topPts[state.binIdx];
      const cell = r.bins[state.binIdx] || { primary: 0, related: 0 };
      ctx.beginPath();
      ctx.arc(pNode[0], pNode[1], 5, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff';
      ctx.fill();
      ctx.lineWidth = 2.4;
      ctx.strokeStyle = r.color;
      ctx.stroke();

      if (focused && (cell.primary > 0 || cell.related > 0)) {
        ctx.font = '700 10.5px "DM Mono", monospace';
        ctx.fillStyle = r.color;
        ctx.textAlign = 'center';
        ctx.fillText(String(cell.primary), pNode[0], pNode[1] - 10);
      }

      // Left-side column tag (full on desktop, crisp compact code on mobile)
      const tagPt = proj(-halfX - 0.18, baseY + 0.08, z);
      ctx.font = '600 ' + (compact ? '9.5px' : '10.5px') + ' "DM Sans", system-ui, sans-serif';
      ctx.fillStyle = r.color;
      ctx.textAlign = 'right';
      const tagText = compact ? r.number : r.shortLabel;
      const minRightX = compact ? 26 : 108;
      ctx.fillText(tagText, Math.max(minRightX, tagPt[0]), Math.min(state.h - 52, tagPt[1]));

      ctx.restore();
    });
  }

  updateReadout();
  requestAnimationFrame(render);
})();

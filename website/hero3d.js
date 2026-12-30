(() => {
  'use strict';

  // Wire "Inspect in 3D" scenario and tier shortcuts on the homepage into the 3D pyramid lab
  document.querySelectorAll('[data-load-case]').forEach((link) => {
    link.addEventListener('click', (e) => {
      const id = link.dataset.loadCase;
      const tier = link.dataset.loadTier;
      if (window.wearableAI3D) {
        e.preventDefault();
        if (id) window.wearableAI3D.selectCase(id);
        if (tier) window.wearableAI3D.selectLayer(tier);
        const target = document.getElementById('explore-3d');
        if (target) target.scrollIntoView({ behavior: 'smooth' });
      }
    });
  });

  document.querySelectorAll('[data-load-tier]:not([data-load-case])').forEach((link) => {
    link.addEventListener('click', (e) => {
      const tier = link.dataset.loadTier;
      if (tier && window.wearableAI3D) {
        e.preventDefault();
        window.wearableAI3D.selectLayer(tier);
        const target = document.getElementById('explore-3d');
        if (target) target.scrollIntoView({ behavior: 'smooth' });
      }
    });
  });

  const canvas = document.getElementById('hero-3d-canvas');
  const pauseBtn = document.getElementById('hero-3d-pause');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const pref = window.matchMedia('(prefers-reduced-motion: reduce)');
  let paused = pref.matches;
  try {
    if (localStorage.getItem('wa-motion-pause') === '1') paused = true;
  } catch (_) {}

  function syncPause(broadcast) {
    if (pauseBtn) {
      const label = paused ? 'Play 3D pyramid animation' : 'Pause 3D pyramid animation';
      pauseBtn.title = label;
      pauseBtn.setAttribute('aria-label', label);
      const path = pauseBtn.querySelector('path');
      if (path) path.setAttribute('d', paused ? 'M5 3L13 8L5 13Z' : 'M5 3v10m6-10v10');
    }
    if (broadcast) {
      try {
        localStorage.setItem('wa-motion-pause', paused ? '1' : '0');
      } catch (_) {}
      window.dispatchEvent(new CustomEvent('wearable-motion', { detail: { active: !paused, source: 'hero' } }));
    }
  }

  if (pauseBtn) {
    pauseBtn.addEventListener('click', () => {
      paused = !paused;
      syncPause(true);
    });
  }
  window.addEventListener('wearable-motion', (e) => {
    if (e.detail && e.detail.source === 'hero') return;
    paused = !(e.detail && e.detail.active);
    syncPause(false);
  });
  if (pref.addEventListener) {
    pref.addEventListener('change', () => {
      paused = pref.matches;
      syncPause(false);
    });
  }
  syncPause(false);

  let w = 360;
  let h = 360;
  let dpr = 1;
  function resize() {
    const rect = canvas.getBoundingClientRect();
    w = Math.max(160, rect.width || 360);
    h = Math.max(160, rect.height || 360);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  window.addEventListener('resize', resize);
  if (typeof ResizeObserver !== 'undefined') {
    new ResizeObserver(() => requestAnimationFrame(resize)).observe(canvas);
  }
  resize();

  // Four tapered glass frustums forming the dynamic Wearable AI Pyramid (Base -> Apex)
  const TIERS = [
    {
      id: 'tier1_sensing',
      short: '01 · Sensing & Signal',
      y0: -1.04,
      y1: -0.58,
      r0: 1.24,
      r1: 0.94,
      rgb: [8, 127, 140],
      edge: '#0a95a4',
      glow: 'rgba(14, 165, 179, 0.34)',
      apex: false,
    },
    {
      id: 'tier2_modeling',
      short: '02 · Biomarker & Model',
      y0: -0.44,
      y1: 0.00,
      r0: 0.90,
      r1: 0.62,
      rgb: [64, 83, 156],
      edge: '#4e67c8',
      glow: 'rgba(78, 103, 200, 0.34)',
      apex: false,
    },
    {
      id: 'tier3_intervention',
      short: '03 · Causal Intervention',
      y0: 0.14,
      y1: 0.56,
      r0: 0.58,
      r1: 0.32,
      rgb: [98, 84, 196],
      edge: '#7062dc',
      glow: 'rgba(112, 98, 220, 0.36)',
      apex: false,
    },
    {
      id: 'tier4_twin',
      short: '04 · Digital Twin & BCI',
      y0: 0.70,
      y1: 1.32,
      r0: 0.30,
      r1: 0.0,
      rgb: [131, 115, 189],
      edge: '#9674e0',
      glow: 'rgba(150, 116, 224, 0.48)',
      apex: true,
    },
  ];

  // Deterministic ascending energy particles along the 4 diagonal pyramid ridges
  const PARTICLES = Array.from({ length: 24 }, (_, i) => ({
    ridge: i % 4,
    phase: (i / 24) + (i % 4) * 0.07,
    speed: 0.19 + (i % 3) * 0.035,
    size: 1.9 + (i % 3) * 0.55,
  }));

  // TimeInfra-inspired dotted orbital telemetry beads
  const ORBIT_DOTS = Array.from({ length: 30 }, (_, i) => ({
    angle: (i / 30) * Math.PI * 2,
    ring: i % 2,
    size: 1.6 + (i % 3) * 0.65,
  }));

  // Studio key light vector (normalized)
  const LIGHT = (() => {
    const lx = 0.52, ly = 0.78, lz = 0.58;
    const len = Math.hypot(lx, ly, lz);
    return [lx / len, ly / len, lz / len];
  })();

  let yaw = 0.64;
  let pitch = 0.34;
  let targetPitch = 0.34;
  let hoverExpand = 0;
  let hoveredTier = null;
  let simTime = 0;
  let dragging = false;
  let dragDist = 0;
  let lastX = 0;
  let lastY = 0;
  let hitZones = [];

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

  function pickTier(mx, my) {
    for (let i = hitZones.length - 1; i >= 0; i--) {
      if (pointInPoly(mx, my, hitZones[i].pts)) return hitZones[i].id;
    }
    return null;
  }

  canvas.addEventListener('pointerdown', (e) => {
    if (typeof canvas.setPointerCapture === 'function') canvas.setPointerCapture(e.pointerId);
    dragging = true;
    dragDist = 0;
    lastX = e.clientX;
    lastY = e.clientY;
    canvas.classList.add('dragging');
  });

  canvas.addEventListener('pointermove', (e) => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    if (dragging) {
      const rawDx = e.clientX - lastX;
      const rawDy = e.clientY - lastY;
      dragDist += Math.hypot(rawDx, rawDy);
      const dx = Math.max(-42, Math.min(42, rawDx));
      const dy = Math.max(-42, Math.min(42, rawDy));
      lastX = e.clientX;
      lastY = e.clientY;
      yaw -= dx * 0.0085;
      targetPitch = Math.max(-0.22, Math.min(0.88, targetPitch + dy * 0.0065));
      return;
    }
    hoveredTier = pickTier(mx, my);
    canvas.style.cursor = hoveredTier ? 'pointer' : 'grab';
  });

  canvas.addEventListener('pointerup', (e) => {
    if (!dragging) return;
    dragging = false;
    canvas.classList.remove('dragging');
    if (dragDist < 6) {
      const rect = canvas.getBoundingClientRect();
      const hit = pickTier(e.clientX - rect.left, e.clientY - rect.top);
      if (hit && window.wearableAI3D) {
        window.wearableAI3D.selectLayer(hit);
        const target = document.getElementById('explore-3d');
        if (target) target.scrollIntoView({ behavior: 'smooth' });
      }
    }
  });

  canvas.addEventListener('pointercancel', () => {
    dragging = false;
    canvas.classList.remove('dragging');
  });

  canvas.addEventListener('pointerleave', () => {
    if (!dragging) {
      hoveredTier = null;
      canvas.style.cursor = 'grab';
    }
  });

  function rotate(v, ax, ay, az) {
    let [x, y, z] = v;
    let c = Math.cos(ay), s = Math.sin(ay);
    [x, z] = [x * c - z * s, x * s + z * c];
    c = Math.cos(ax); s = Math.sin(ax);
    [y, z] = [y * c - z * s, y * s + z * c];
    if (az) {
      c = Math.cos(az); s = Math.sin(az);
      [x, y] = [x * c - y * s, x * s + y * c];
    }
    return [x, y, z];
  }

  function project(v) {
    const scale = Math.min(w, h) * 0.72;
    const k = 1 / (4.05 - v[2]);
    return [v[0] * k * scale + w * 0.5, -v[1] * k * scale + h * 0.53, v[2], k];
  }

  function faceNormal(a, b, c) {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    const nx = uy * vz - uz * vy;
    const ny = uz * vx - ux * vz;
    const nz = ux * vy - uy * vx;
    const len = Math.hypot(nx, ny, nz) || 1;
    return [nx / len, ny / len, nz / len];
  }

  function mixRgb(rgb, lightFactor) {
    const lift = Math.max(-0.22, Math.min(0.45, (lightFactor - 0.35) * 0.85));
    const r = Math.round(Math.max(0, Math.min(255, rgb[0] + (lift > 0 ? (255 - rgb[0]) * lift : rgb[0] * lift))));
    const g = Math.round(Math.max(0, Math.min(255, rgb[1] + (lift > 0 ? (255 - rgb[1]) * lift : rgb[1] * lift))));
    const b = Math.round(Math.max(0, Math.min(255, rgb[2] + (lift > 0 ? (255 - rgb[2]) * lift : rgb[2] * lift))));
    return [r, g, b];
  }

  function drawRoundedPill(x, y, text, color) {
    ctx.save();
    ctx.font = '600 10.5px "DM Sans", system-ui, sans-serif';
    const tw = ctx.measureText(text).width;
    const pw = tw + 16;
    const ph = 22;
    const px = Math.max(8, Math.min(w - pw - 8, x - pw / 2));
    const py = Math.max(8, Math.min(h - ph - 8, y - ph / 2));
    ctx.beginPath();
    if (typeof ctx.roundRect === 'function') ctx.roundRect(px, py, pw, ph, 11);
    else ctx.rect(px, py, pw, ph);
    ctx.fillStyle = 'rgba(24, 30, 59, 0.92)';
    ctx.fill();
    ctx.lineWidth = 1.15;
    ctx.strokeStyle = color;
    ctx.stroke();
    ctx.fillStyle = '#ffffff';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, px + pw / 2, py + ph / 2 + 0.5);
    ctx.restore();
  }

  function drawOrbitArc(backHalf) {
    // Sleek TimeInfra-styled dotted + continuous tilted telemetry halos
    const rings = [
      { r: 1.56, tiltX: 0.42, tiltZ: 0.24, yOff: -0.18, col: 'rgba(64, 83, 156, 0.28)', speed: 0.32 },
      { r: 1.38, tiltX: -0.34, tiltZ: -0.26, yOff: 0.16, col: 'rgba(131, 115, 189, 0.26)', speed: -0.24 },
    ];
    rings.forEach((rg, ri) => {
      const steps = 64;
      for (let i = 0; i < steps; i++) {
        const a0 = (i / steps) * Math.PI * 2;
        const a1 = ((i + 1) / steps) * Math.PI * 2;
        const v0 = rotate([Math.cos(a0) * rg.r, rg.yOff, Math.sin(a0) * rg.r], rg.tiltX, 0, rg.tiltZ);
        const v1 = rotate([Math.cos(a1) * rg.r, rg.yOff, Math.sin(a1) * rg.r], rg.tiltX, 0, rg.tiltZ);
        const r0 = rotate(v0, pitch, yaw, 0);
        const r1 = rotate(v1, pitch, yaw, 0);
        const zMid = (r0[2] + r1[2]) * 0.5;
        if (backHalf ? zMid >= 0 : zMid < 0) continue;
        const p0 = project(r0);
        const p1 = project(r1);
        ctx.beginPath();
        ctx.moveTo(p0[0], p0[1]);
        ctx.lineTo(p1[0], p1[1]);
        ctx.strokeStyle = rg.col;
        ctx.lineWidth = backHalf ? 1.05 : 1.35;
        ctx.stroke();
      }

      // TimeInfra signature dotted beads orbiting the halo
      ORBIT_DOTS.forEach((dot, idx) => {
        if (dot.ring !== ri) return;
        const a = dot.angle + simTime * rg.speed;
        const raw = rotate([Math.cos(a) * rg.r, rg.yOff, Math.sin(a) * rg.r], rg.tiltX, 0, rg.tiltZ);
        const rot = rotate(raw, pitch, yaw, 0);
        if (backHalf ? rot[2] >= 0 : rot[2] < 0) return;
        const p = project(rot);
        const alpha = backHalf ? 0.34 : (0.55 + 0.38 * Math.min(1, Math.max(0, rot[2] / 1.5)));
        const palette = ['#465598', '#6E85C9', '#919EDF', '#AFABE2', '#8373BD'];
        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.beginPath();
        ctx.arc(p[0], p[1], dot.size * (backHalf ? 0.8 : 1.05), 0, Math.PI * 2);
        ctx.fillStyle = palette[idx % palette.length];
        ctx.fill();
        ctx.restore();
      });
    });
  }

  function frame() {
    requestAnimationFrame(frame);
    if (!paused && !dragging) {
      yaw += 0.0052;
      simTime += 0.016;
    }
    pitch += (targetPitch - pitch) * 0.12;
    const wantExpand = hoveredTier ? 1.0 : 0.0;
    hoverExpand += (wantExpand - hoverExpand) * 0.10;
    const roll = Math.sin(simTime * 0.48) * 0.06;

    ctx.clearRect(0, 0, w, h);

    // Soft floating ambient caustic shadow under pyramid base
    const shadowScale = 1 - Math.sin(simTime * 1.25) * 0.035;
    const baseProj = project(rotate([0, -1.36, 0], pitch, yaw, 0));
    const shGrad = ctx.createRadialGradient(baseProj[0], baseProj[1], 4, baseProj[0], baseProj[1], w * 0.30 * shadowScale);
    shGrad.addColorStop(0, 'rgba(64, 83, 156, 0.18)');
    shGrad.addColorStop(0.55, 'rgba(131, 115, 189, 0.07)');
    shGrad.addColorStop(1, 'rgba(64, 83, 156, 0)');
    ctx.save();
    ctx.translate(baseProj[0], baseProj[1]);
    ctx.scale(1.25, 0.40);
    ctx.beginPath();
    ctx.arc(0, 0, w * 0.28 * shadowScale, 0, Math.PI * 2);
    ctx.fillStyle = shGrad;
    ctx.fill();
    ctx.restore();

    // Back half of tilted telemetry halos
    drawOrbitArc(true);

    // Build all 4 floating glass frustum faces for true painter's depth sorting
    const faces = [];
    const tierTopCenters = [];
    const ridgeCorners = [[], [], [], []];
    hitZones = [];

    TIERS.forEach((tier, tIdx) => {
      const floatBob = Math.sin(simTime * 1.4 - tIdx * 0.65) * 0.032;
      const expandLift = (tIdx - 1.5) * 0.075 * hoverExpand;
      const isHover = hoveredTier === tier.id;
      const hoverBoost = isHover ? 0.03 : 0;
      const dy = floatBob + expandLift + hoverBoost;

      const y0 = tier.y0 + dy;
      const y1 = tier.y1 + dy;
      const r0 = tier.r0;
      const r1 = tier.r1;

      const bPts3 = [
        [-r0, y0, -r0],
        [r0, y0, -r0],
        [r0, y0, r0],
        [-r0, y0, r0],
      ].map((v) => rotate(v, pitch, yaw, roll));

      let tPts3;
      if (tier.apex) {
        const apexPt = rotate([0, y1, 0], pitch, yaw, roll);
        tPts3 = [apexPt, apexPt, apexPt, apexPt];
      } else {
        tPts3 = [
          [-r1, y1, -r1],
          [r1, y1, -r1],
          [r1, y1, r1],
          [-r1, y1, r1],
        ].map((v) => rotate(v, pitch, yaw, roll));
      }

      for (let k = 0; k < 4; k++) {
        ridgeCorners[k].push(bPts3[k], tPts3[k]);
      }

      const bProj = bPts3.map(project);
      const tProj = tPts3.map(project);
      tierTopCenters.push({ tier, tIdx, center: project(rotate([0, (y0 + y1) * 0.5, 0], pitch, yaw, roll)), apexPt: tier.apex ? tProj[0] : null });

      // Bottom plate
      faces.push({
        tier,
        tIdx,
        isHover,
        kind: 'bottom',
        pts3: [bPts3[0], bPts3[3], bPts3[2], bPts3[1]],
        pts2: [bProj[0], bProj[3], bProj[2], bProj[1]],
        z: (bPts3[0][2] + bPts3[1][2] + bPts3[2][2] + bPts3[3][2]) * 0.25,
      });

      // Four sloped glass walls
      for (let side = 0; side < 4; side++) {
        const next = (side + 1) % 4;
        const pts3 = tier.apex
          ? [bPts3[side], bPts3[next], tPts3[0]]
          : [bPts3[side], bPts3[next], tPts3[next], tPts3[side]];
        const pts2 = tier.apex
          ? [bProj[side], bProj[next], tProj[0]]
          : [bProj[side], bProj[next], tProj[next], tProj[side]];
        const zAvg = pts3.reduce((acc, p) => acc + p[2], 0) / pts3.length;
        faces.push({ tier, tIdx, isHover, kind: 'side', pts3, pts2, z: zAvg });
      }

      // Top glass deck (tiers 1..3)
      if (!tier.apex) {
        faces.push({
          tier,
          tIdx,
          isHover,
          kind: 'top',
          pts3: [tPts3[0], tPts3[1], tPts3[2], tPts3[3]],
          pts2: [tProj[0], tProj[1], tProj[2], tProj[3]],
          z: (tPts3[0][2] + tPts3[1][2] + tPts3[2][2] + tPts3[3][2]) * 0.25 + 0.01,
        });
      }

      // Embedded live biosignal waveform inside Tier 1 base deck
      if (tIdx === 0) {
        const wavePts = [];
        for (let k = 0; k <= 28; k++) {
          const u = k / 28;
          const lx = -0.82 + u * 1.64;
          const ph = ((u * 2.4 + simTime * 0.45) % 1 + 1) % 1;
          const ecg =
            0.16 * Math.exp(-Math.pow((ph - 0.36) / 0.04, 2)) -
            0.06 * Math.exp(-Math.pow((ph - 0.43) / 0.035, 2)) +
            0.045 * Math.exp(-Math.pow((ph - 0.62) / 0.08, 2));
          const rot = rotate([lx, (y0 + y1) * 0.5 + ecg, 0], pitch, yaw, roll);
          wavePts.push(project(rot));
        }
        faces.push({ tier, tIdx, isHover, kind: 'wave', wavePts, z: rotate([0, (y0 + y1) * 0.5, 0], pitch, yaw, roll)[2] + 0.02 });
      }

      // Embedded biomarker bars inside Tier 2
      if (tIdx === 1) {
        const barCenter = rotate([0, (y0 + y1) * 0.5, 0], pitch, yaw, roll);
        const bars = [];
        for (let b = 0; b < 7; b++) {
          const bx = -0.48 + (b / 6) * 0.96;
          const bh = 0.14 + 0.13 * Math.abs(Math.sin(simTime * 1.6 + b * 0.9));
          bars.push([
            project(rotate([bx, y0 + 0.06, 0], pitch, yaw, roll)),
            project(rotate([bx, y0 + 0.06 + bh, 0], pitch, yaw, roll)),
          ]);
        }
        faces.push({ tier, tIdx, isHover, kind: 'bars', bars, z: barCenter[2] + 0.02 });
      }

      // Embedded diverging causal curves inside Tier 3
      if (tIdx === 2) {
        const fPts = [], cfPts = [];
        for (let k = 0; k <= 16; k++) {
          const u = k / 16;
          const lx = -0.34 + u * 0.68;
          const ym = (y0 + y1) * 0.5 - 0.04;
          fPts.push(project(rotate([lx, ym - 0.04 * u, -0.06], pitch, yaw, roll)));
          cfPts.push(project(rotate([lx, ym + 0.15 * Math.pow(u, 1.25), 0.06], pitch, yaw, roll)));
        }
        faces.push({ tier, tIdx, isHover, kind: 'causal', fPts, cfPts, z: rotate([0, (y0 + y1) * 0.5, 0], pitch, yaw, roll)[2] + 0.02 });
      }
    });

    // Sort all faces & internal data elements back-to-front
    faces.sort((a, b) => a.z - b.z);

    faces.forEach((f) => {
      if (f.kind === 'wave') {
        ctx.save();
        ctx.beginPath();
        f.wavePts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2.1;
        ctx.shadowColor = 'rgba(8, 127, 140, 0.75)';
        ctx.shadowBlur = 7;
        ctx.stroke();
        ctx.restore();
        return;
      }
      if (f.kind === 'bars') {
        ctx.save();
        ctx.lineCap = 'round';
        ctx.lineWidth = 3.2;
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.88)';
        f.bars.forEach(([p0, p1]) => {
          ctx.beginPath();
          ctx.moveTo(p0[0], p0[1]);
          ctx.lineTo(p1[0], p1[1]);
          ctx.stroke();
        });
        ctx.restore();
        return;
      }
      if (f.kind === 'causal') {
        ctx.save();
        ctx.beginPath();
        ctx.setLineDash([3, 3]);
        f.fPts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
        ctx.strokeStyle = 'rgba(255, 232, 185, 0.9)';
        ctx.lineWidth = 1.6;
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.beginPath();
        f.cfPts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2.1;
        ctx.stroke();
        ctx.restore();
        return;
      }

      const n = faceNormal(f.pts3[0], f.pts3[1], f.pts3[2]);
      const ndl = Math.abs(n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]);
      const shaded = mixRgb(f.tier.rgb, f.kind === 'top' ? ndl + 0.28 : ndl);
      const baseAlpha = f.kind === 'top' ? 0.42 : (f.kind === 'bottom' ? 0.19 : 0.31);
      const alpha = Math.min(0.84, baseAlpha + (f.isHover ? 0.18 : 0) + (f.tier.apex ? 0.14 : 0));

      ctx.beginPath();
      f.pts2.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.closePath();

      // Subtle glass gradient fill on each facet
      const pFirst = f.pts2[0];
      const pOpp = f.pts2[Math.min(2, f.pts2.length - 1)];
      const grad = ctx.createLinearGradient(pFirst[0], pFirst[1], pOpp[0], pOpp[1]);
      grad.addColorStop(0, `rgba(${shaded[0]}, ${shaded[1]}, ${shaded[2]}, ${alpha.toFixed(3)})`);
      grad.addColorStop(1, `rgba(${Math.min(255, shaded[0] + 34)}, ${Math.min(255, shaded[1] + 34)}, ${Math.min(255, shaded[2] + 38)}, ${(alpha * 0.72).toFixed(3)})`);
      ctx.fillStyle = grad;
      ctx.fill();

      // Specular glass edge highlight
      ctx.lineWidth = f.isHover ? 1.85 : (f.kind === 'top' ? 1.35 : 1.05);
      ctx.strokeStyle = f.isHover
        ? '#ffffff'
        : (f.kind === 'top' ? 'rgba(255, 255, 255, 0.78)' : f.tier.edge);
      ctx.stroke();

      if (f.kind === 'side' || f.kind === 'top') {
        hitZones.push({ id: f.tier.id, pts: f.pts2 });
      }
    });

    // Subtle ascending glass energy filaments along the 4 diagonal pyramid edges
    ctx.save();
    for (let k = 0; k < 4; k++) {
      const bBot = project(ridgeCorners[k][0]);
      const tTop = project(ridgeCorners[k][ridgeCorners[k].length - 1]);
      ctx.beginPath();
      ctx.setLineDash([2, 5]);
      ctx.moveTo(bBot[0], bBot[1]);
      ctx.lineTo(tTop[0], tTop[1]);
      ctx.strokeStyle = 'rgba(131, 115, 189, 0.28)';
      ctx.lineWidth = 1.0;
      ctx.stroke();
    }
    ctx.setLineDash([]);
    ctx.restore();

    // Ascending luminous energy particles climbing Base -> Apex
    PARTICLES.forEach((pt) => {
      const progress = (pt.phase + simTime * pt.speed) % 1;
      const y = -1.04 + progress * 2.36;
      const r = 1.24 * (1 - progress);
      const signs = [[-1, -1], [1, -1], [1, 1], [-1, 1]][pt.ridge];
      const v = rotate([signs[0] * r, y, signs[1] * r], pitch, yaw, roll);
      const p = project(v);
      const tierCol = progress < 0.28 ? '#0da4b4' : (progress < 0.56 ? '#4e67c8' : (progress < 0.80 ? '#7464e0' : '#b284f5'));
      const fade = Math.sin(progress * Math.PI);
      ctx.save();
      ctx.globalAlpha = 0.88 * fade;
      ctx.beginPath();
      ctx.arc(p[0], p[1], pt.size, 0, Math.PI * 2);
      ctx.fillStyle = tierCol;
      ctx.shadowColor = tierCol;
      ctx.shadowBlur = 8;
      ctx.fill();
      ctx.restore();
    });

    // Luminous Digital Twin Apex Star & Neural Halo at the pinnacle
    const apexInfo = tierTopCenters[tierTopCenters.length - 1];
    if (apexInfo && apexInfo.apexPt) {
      const [ax, ay] = apexInfo.apexPt;
      const pulse = 1 + Math.sin(simTime * 2.8) * 0.16;
      const aura = ctx.createRadialGradient(ax, ay, 1, ax, ay, 24 * pulse);
      aura.addColorStop(0, 'rgba(255, 255, 255, 0.96)');
      aura.addColorStop(0.28, 'rgba(155, 118, 232, 0.55)');
      aura.addColorStop(0.68, 'rgba(110, 133, 201, 0.18)');
      aura.addColorStop(1, 'rgba(110, 133, 201, 0)');
      ctx.beginPath();
      ctx.arc(ax, ay, 24 * pulse, 0, Math.PI * 2);
      ctx.fillStyle = aura;
      ctx.fill();

      // Subtle concentric neural/BCI pulse ring
      ctx.beginPath();
      ctx.ellipse(ax, ay, 13 * pulse, 5.2 * pulse, 0, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(131, 115, 189, 0.52)';
      ctx.lineWidth = 1.15;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(ax, ay, 3.6, 0, Math.PI * 2);
      ctx.fillStyle = '#ffffff';
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = '#7658ca';
      ctx.stroke();
    }

    // Front half of tilted telemetry halos (properly occludes in front of pyramid)
    drawOrbitArc(false);

    // Sleek floating pill tooltip when user hovers a specific pyramid tier
    if (hoveredTier) {
      const found = tierTopCenters.find((item) => item.tier.id === hoveredTier);
      if (found) {
        drawRoundedPill(found.center[0], found.center[1] - 18, found.tier.short + ' · Click to explore', found.tier.edge);
      }
    }
  }

  requestAnimationFrame(frame);
})();

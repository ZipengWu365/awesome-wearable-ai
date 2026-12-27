(() => {
  'use strict';

  // Wire "Inspect in 3D" jumps on homepage publication cards into the 3D stack lab
  document.querySelectorAll('[data-load-case]').forEach((link) => {
    link.addEventListener('click', (e) => {
      const id = link.dataset.loadCase;
      if (id && window.wearableAI3D) {
        e.preventDefault();
        window.wearableAI3D.selectCase(id);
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
      const label = paused ? 'Play 3D prism animation' : 'Pause 3D prism animation';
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

  let w = 320;
  let h = 320;
  let dpr = 1;
  function resize() {
    const rect = canvas.getBoundingClientRect();
    w = Math.max(140, rect.width || 320);
    h = Math.max(140, rect.height || 320);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  window.addEventListener('resize', resize);
  if (typeof ResizeObserver !== 'undefined') new ResizeObserver(resize).observe(canvas);
  resize();

  // Four stacked translucent research-column plates inside the rotating prism
  const plates = [
    { y: 0.66, color: '#087f8c', fill: 'rgba(8, 127, 140, 0.16)', stroke: 'rgba(8, 127, 140, 0.72)', label: '01' },
    { y: 0.22, color: '#5266c8', fill: 'rgba(82, 102, 200, 0.16)', stroke: 'rgba(82, 102, 200, 0.72)', label: '02' },
    { y: -0.22, color: '#7e5ca8', fill: 'rgba(126, 92, 168, 0.16)', stroke: 'rgba(126, 92, 168, 0.72)', label: '03' },
    { y: -0.66, color: '#b97936', fill: 'rgba(185, 121, 54, 0.16)', stroke: 'rgba(185, 121, 54, 0.72)', label: '04' },
  ];

  const cubeVerts = [
    [-0.95, -0.95, -0.95], [0.95, -0.95, -0.95], [0.95, 0.95, -0.95], [-0.95, 0.95, -0.95],
    [-0.95, -0.95, 0.95], [0.95, -0.95, 0.95], [0.95, 0.95, 0.95], [-0.95, 0.95, 0.95],
  ];
  const cubeEdges = [
    [0, 1], [1, 2], [2, 3], [3, 0],
    [4, 5], [5, 6], [6, 7], [7, 4],
    [0, 4], [1, 5], [2, 6], [3, 7],
  ];

  // Deterministic orbital signal beads (no Math.random flicker)
  const nodes = Array.from({ length: 18 }, (_, i) => ({
    angle: (i / 18) * Math.PI * 2,
    radius: 1.24 + (i % 3) * 0.12,
    tilt: (i % 2 === 0 ? 0.42 : -0.36),
    speed: (i % 2 === 0 ? 0.55 : -0.45),
    color: plates[i % plates.length].color,
    size: 2.0 + (i % 3) * 0.7,
  }));

  let yaw = 0.62;
  let pitch = 0.44;
  let targetPitch = 0.44;
  let simTime = 0;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;

  canvas.addEventListener('pointerdown', (e) => {
    if (typeof canvas.setPointerCapture === 'function') canvas.setPointerCapture(e.pointerId);
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    canvas.classList.add('dragging');
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const dx = Math.max(-40, Math.min(40, e.clientX - lastX));
    const dy = Math.max(-40, Math.min(40, e.clientY - lastY));
    lastX = e.clientX;
    lastY = e.clientY;
    yaw -= dx * 0.008;
    targetPitch = Math.max(-0.95, Math.min(0.95, targetPitch + dy * 0.007));
  });
  const endDrag = () => {
    dragging = false;
    canvas.classList.remove('dragging');
  };
  canvas.addEventListener('pointerup', endDrag);
  canvas.addEventListener('pointercancel', endDrag);

  function rotate(v, ax, ay, az) {
    let [x, y, z] = v;
    let c = Math.cos(ay), s = Math.sin(ay);
    [x, z] = [x * c - z * s, x * s + z * c];
    c = Math.cos(ax); s = Math.sin(ax);
    [y, z] = [y * c - z * s, y * s + z * c];
    c = Math.cos(az); s = Math.sin(az);
    [x, y] = [x * c - y * s, x * s + y * c];
    return [x, y, z];
  }

  function project(v) {
    const scale = Math.min(w, h) * 0.56;
    const k = 1 / (3.85 - v[2]);
    return [v[0] * k * scale + w / 2, -v[1] * k * scale + h / 2, v[2]];
  }

  function ecgPulse(phase) {
    const p = ((phase % 1) + 1) % 1;
    return (
      0.16 * Math.exp(-Math.pow((p - 0.34) / 0.028, 2)) -
      0.06 * Math.exp(-Math.pow((p - 0.40) / 0.032, 2)) +
      0.05 * Math.exp(-Math.pow((p - 0.60) / 0.08, 2))
    );
  }

  function drawRing(tiltX, tiltZ, radius, color, phaseShift, isEcg) {
    const steps = 72;
    ctx.beginPath();
    for (let i = 0; i <= steps; i++) {
      const a = (i / steps) * Math.PI * 2;
      const pulse = isEcg ? ecgPulse((i / steps) * 3 + phaseShift) : Math.sin(a * 4 + phaseShift * 6) * 0.045;
      const r = radius + pulse;
      const raw = [Math.cos(a) * r, pulse * 0.65, Math.sin(a) * r];
      const tilted = rotate(raw, tiltX, 0, tiltZ);
      const p = project(rotate(tilted, pitch, yaw, 0));
      if (i === 0) ctx.moveTo(p[0], p[1]);
      else ctx.lineTo(p[0], p[1]);
    }
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.45;
    ctx.stroke();
  }

  function frame() {
    requestAnimationFrame(frame);
    if (!paused && !dragging) {
      yaw += 0.0042;
      simTime += 0.016;
    }
    pitch += (targetPitch - pitch) * 0.12;
    const roll = Math.sin(simTime * 0.55) * 0.12;

    ctx.clearRect(0, 0, w, h);

    // Outer biosignal orbital rings (ECG + PPG pulse halo)
    drawRing(0.46, 0.24, 1.30, 'rgba(8, 127, 140, 0.36)', simTime * 0.22, true);
    drawRing(-0.42, -0.28, 1.18, 'rgba(82, 102, 200, 0.30)', -simTime * 0.18, false);

    // Bounding prism wireframe
    const pVerts = cubeVerts.map((v) => project(rotate(v, pitch, yaw, roll)));
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    cubeEdges.forEach(([i, j]) => {
      const a = pVerts[i];
      const b = pVerts[j];
      const depth = 0.22 + 0.36 * (((a[2] + b[2]) * 0.5 + 1.5) / 3);
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      ctx.lineTo(b[0], b[1]);
      ctx.strokeStyle = `rgba(24, 30, 59, ${depth.toFixed(3)})`;
      ctx.lineWidth = 1.05;
      ctx.stroke();
    });

    // Sort 4 research-column glass plates back-to-front by projected depth
    const sortedPlates = plates
      .map((pl) => {
        const s = 0.84;
        const corners = [
          [-s, pl.y, -s],
          [s, pl.y, -s],
          [s, pl.y, s],
          [-s, pl.y, s],
        ].map((v) => project(rotate(v, pitch, yaw, roll)));
        const center = project(rotate([0, pl.y, 0], pitch, yaw, roll));
        return { pl, corners, z: center[2] };
      })
      .sort((a, b) => a.z - b.z);

    sortedPlates.forEach(({ pl, corners }) => {
      ctx.beginPath();
      corners.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
      ctx.closePath();
      ctx.fillStyle = pl.fill;
      ctx.fill();
      ctx.lineWidth = 1.45;
      ctx.strokeStyle = pl.stroke;
      ctx.stroke();

      // Embedded mini waveform across each 3D plate
      ctx.beginPath();
      for (let k = 0; k <= 24; k++) {
        const u = k / 24;
        const lx = -0.68 + u * 1.36;
        const ly = pl.y + 0.08 * Math.sin(u * Math.PI * 4 + simTime * 1.8 + pl.y * 4);
        const pt = project(rotate([lx, ly, 0], pitch, yaw, roll));
        if (k === 0) ctx.moveTo(pt[0], pt[1]);
        else ctx.lineTo(pt[0], pt[1]);
      }
      ctx.strokeStyle = pl.color;
      ctx.lineWidth = 1.75;
      ctx.stroke();
    });

    // Corner vertices
    pVerts.forEach((p) => {
      ctx.beginPath();
      ctx.arc(p[0], p[1], 2.2, 0, Math.PI * 2);
      ctx.fillStyle = '#181e3b';
      ctx.fill();
    });

    // Orbiting sensor data beads
    nodes.forEach((nd) => {
      const a = nd.angle + simTime * nd.speed;
      const raw = [Math.cos(a) * nd.radius, Math.sin(a * 2) * 0.14, Math.sin(a) * nd.radius];
      const tilted = rotate(raw, nd.tilt, 0, 0.22);
      const p = project(rotate(tilted, pitch, yaw, 0));
      const alpha = 0.35 + 0.55 * Math.max(0, Math.min(1, (p[2] + 1.5) / 3));
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      ctx.arc(p[0], p[1], nd.size, 0, Math.PI * 2);
      ctx.fillStyle = nd.color;
      ctx.fill();
      ctx.restore();
    });
  }

  requestAnimationFrame(frame);
})();

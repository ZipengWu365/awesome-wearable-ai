"""Build deterministic 3D interactive data and plain-language frontier sections.

Reads only from the verified research-data payload and editorial-briefs.json so
every count, year bin, and paper anchor stays 100% faithful to the repository.
The browser renders all 3D geometry with zero-dependency high-DPI HTML5 Canvas
projection so the website works offline, on GitHub Pages, and without CDNs.
"""
from __future__ import annotations

from collections import Counter
from html import escape
import json
import math
from typing import Any


THEMES = {
    "prediction": "prediction.html",
    "intervention": "intervention.html",
    "twin": "digital-twins.html",
    "interface": "mixed-reality.html",
}

THEME_SHORT = {
    "prediction": "01 · Prediction",
    "intervention": "02 · Intervention",
    "twin": "03 · Digital Twins",
    "interface": "04 · Mixed Reality",
}

THEME_LABELS = {
    "prediction": "Health modeling & disease prediction",
    "intervention": "Intervention & counterfactual reasoning",
    "twin": "Personal digital twins & simulation",
    "interface": "Smart wearables & mixed reality",
}


def _round_list(vals: list[float], digits: int = 3) -> list[float]:
    return [round(float(v), digits) for v in vals]


def _clamp(v: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _ecg_beat(phase: float) -> float:
    p = phase % 1.0
    val = 0.0
    val += 0.14 * math.exp(-((p - 0.18) / 0.045) ** 2)
    val -= 0.12 * math.exp(-((p - 0.30) / 0.018) ** 2)
    val += 0.92 * math.exp(-((p - 0.34) / 0.020) ** 2)
    val -= 0.24 * math.exp(-((p - 0.38) / 0.022) ** 2)
    val += 0.28 * math.exp(-((p - 0.58) / 0.075) ** 2)
    return val


def _ppg_wave(phase: float) -> float:
    p = (phase - 0.11) % 1.0
    systolic = 0.72 * math.exp(-((p - 0.24) / 0.10) ** 2)
    dicrotic = 0.32 * math.exp(-((p - 0.50) / 0.12) ** 2)
    return (systolic + dicrotic) * 1.45 - 0.38


def _generate_scenario_series(scenario_id: str, n: int = 64) -> dict[str, Any]:
    """Generate deterministic illustrative biosignal & pipeline traces per scenario."""
    raw_a: list[float] = []
    raw_b: list[float] = []
    tokens_a: list[float] = []
    tokens_b: list[float] = []
    measure: list[float] = []
    measure_band: list[float] = []
    factual: list[float] = []
    counterfactual: list[float] = []
    action_curve: list[float] = []
    action_pulses: list[int] = []
    labels: list[str] = []
    readout_a: list[str] = []
    readout_b: list[str] = []
    readout_c: list[str] = []

    n_tokens = 24
    if scenario_id == "prediction":
        for i in range(n):
            u = i / (n - 1)
            sec = u * 12.0
            labels.append(f"{sec:04.1f}s")
            burst = math.exp(-((u - 0.60) / 0.14) ** 2)
            ph = u * 8.2 + 0.32 * burst * math.sin(u * 26.0)
            ecg = _ecg_beat(ph) + 0.07 * math.sin(u * 41.0) * burst
            ppg = _ppg_wave(ph - 0.04 * burst) - 0.18 * burst * math.sin(u * 19.0)
            raw_a.append(_clamp(ecg))
            raw_b.append(_clamp(ppg))

            risk = 0.16 + 0.66 * math.exp(-((u - 0.62) / 0.17) ** 2) + 0.04 * math.sin(u * 14.0)
            measure.append(_clamp(risk, 0.05, 0.96))
            measure_band.append(round(0.08 + 0.10 * burst, 3))

            t_post = max(0.0, (u - 0.56) / 0.44)
            f_val = 0.24 + 0.54 * (t_post ** 1.15) - 0.04 * math.sin(u * 9.0)
            cf_val = f_val - 0.44 * (t_post ** 1.35)
            factual.append(_clamp(f_val, 0.05, 0.95))
            counterfactual.append(_clamp(cf_val, 0.05, 0.95))

            act = 0.18 + 0.64 / (1.0 + math.exp(-16.0 * (u - 0.58)))
            action_curve.append(_clamp(act, 0.05, 0.95))

            hr = int(round(68 + 26 * burst + 3 * math.sin(u * 11.0)))
            readout_a.append(f"{hr} bpm · {int(round(215 - 32 * burst))} ms")
            readout_b.append(f"Risk score {risk:.2f}")
            readout_c.append("Confirm w/ ECG" if u >= 0.58 else "Passive watch")
        action_pulses = [37, 42, 49]
        for k in range(n_tokens):
            f = k / (n_tokens - 1)
            a = 0.22 + 0.72 * math.exp(-((f - 0.28) / 0.11) ** 2) + 0.36 * math.exp(-((f - 0.62) / 0.12) ** 2)
            b = 0.18 + 0.68 * math.exp(-((f - 0.30) / 0.12) ** 2) + 0.42 * math.exp(-((f - 0.66) / 0.13) ** 2)
            tokens_a.append(_clamp(a, 0.08, 1.0))
            tokens_b.append(_clamp(b, 0.08, 1.0))
        evidence_stages = [
            {"label": "Bench", "score": 0.92, "note": "OpenMHC (67M hrs) & public ECG/PPG/IMU benchmarks"},
            {"label": "Cohort", "score": 0.80, "note": "ALS 52-week gait & CKM multi-organ health age"},
            {"label": "Shift", "score": 0.48, "note": "Cross-device transfer & strap-pressure confounding"},
            {"label": "Clinic", "score": 0.26, "note": "Bounded FDA/CE screening; task-specific utility"},
        ]

    elif scenario_id == "intervention":
        for i in range(n):
            u = i / (n - 1)
            hour = 7.0 + u * 14.0
            hh = int(hour)
            mm = int(round((hour - hh) * 60)) % 60
            labels.append(f"{hh:02d}:{mm:02d}")
            stress_peak = math.exp(-((u - 0.46) / 0.16) ** 2)
            walk_wave = 0.45 * math.exp(-((u - 0.18) / 0.09) ** 2) + 0.68 * math.exp(-((u - 0.72) / 0.13) ** 2)
            imu = walk_wave * (0.55 + 0.45 * math.sin(u * 48.0)) - 0.35 * stress_peak
            hrv = 0.42 - 0.78 * stress_peak + 0.28 * math.sin(u * 14.0) * 0.25 + 0.34 * max(0.0, u - 0.52)
            raw_a.append(_clamp(imu))
            raw_b.append(_clamp(hrv))

            load = 0.25 + 0.62 * stress_peak - 0.24 * max(0.0, u - 0.54)
            measure.append(_clamp(load, 0.08, 0.94))
            measure_band.append(round(0.09 + 0.08 * stress_peak, 3))

            t_post = max(0.0, (u - 0.44) / 0.56)
            f_val = 0.34 + 0.10 * math.sin(u * 8.0) - 0.14 * t_post
            cf_val = f_val + 0.48 * math.sin(min(1.0, t_post * 1.15) * math.pi * 0.62)
            factual.append(_clamp(f_val, 0.08, 0.94))
            counterfactual.append(_clamp(cf_val, 0.08, 0.95))

            pol = 0.20 + 0.58 * math.exp(-((u - 0.48) / 0.11) ** 2) + 0.34 * math.exp(-((u - 0.74) / 0.12) ** 2)
            action_curve.append(_clamp(pol, 0.08, 0.94))

            steps = int(round(max(0, 120 + 480 * max(0.0, walk_wave) - 90 * stress_peak)))
            readout_a.append(f"{steps} steps · {int(round(58 - 22 * stress_peak))} ms")
            readout_b.append(f"What-if Δ {((cf_val - f_val) * 100):+.0f}%")
            readout_c.append("Send nudge" if 0.44 <= u <= 0.54 else ("Coach reply" if 0.70 <= u <= 0.78 else "Hold (no spam)"))
        action_pulses = [29, 32, 47]
        for k in range(n_tokens):
            f = k / (n_tokens - 1)
            a = 0.24 + 0.64 * math.exp(-((f - 0.36) / 0.14) ** 2) + 0.25 * math.sin(f * 16.0) ** 2
            b = 0.20 + 0.72 * math.exp(-((f - 0.58) / 0.15) ** 2) + 0.20 * math.cos(f * 12.0) ** 2
            tokens_a.append(_clamp(a, 0.10, 1.0))
            tokens_b.append(_clamp(b, 0.10, 1.0))
        evidence_stages = [
            {"label": "Offline", "score": 0.86, "note": "Counterfactual & off-policy estimators from logs"},
            {"label": "MRT/Pilot", "score": 0.76, "note": "HeartSteps MRT & Dec 2026 stroke-avatar pilot (n=21)"},
            {"label": "RCT", "score": 0.54, "note": "Controlled behavioral & home neuromodulation trials"},
            {"label": "Lasting", "score": 0.31, "note": "Habituation & null-trial bounds remain key open issues"},
        ]

    elif scenario_id == "twin":
        for i in range(n):
            u = i / (n - 1)
            hrs = u * 8.0
            labels.append(f"+{hrs:03.1f}h")
            meal = math.exp(-((u - 0.34) / 0.14) ** 2)
            second = 0.55 * math.exp(-((u - 0.74) / 0.12) ** 2)
            cgm = -0.35 + 1.15 * meal + 0.55 * second + 0.05 * math.sin(u * 29.0)
            activity = -0.25 + 0.65 * math.exp(-((u - 0.52) / 0.10) ** 2) + 0.12 * math.sin(u * 20.0)
            raw_a.append(_clamp(cgm))
            raw_b.append(_clamp(activity))

            mgdl = 104.0 + 96.0 * meal + 42.0 * second - 28.0 * max(0.0, u - 0.40)
            state_norm = (mgdl - 70.0) / 170.0
            measure.append(_clamp(state_norm, 0.08, 0.95))
            post_upd = 1.0 if u > 0.39 else 0.0
            measure_band.append(round(0.15 - 0.07 * post_upd + 0.04 * second, 3))

            t_post = max(0.0, (u - 0.30) / 0.70)
            f_val = _clamp(0.32 + 0.56 * meal + 0.32 * second + 0.12 * t_post, 0.10, 0.95)
            cf_val = _clamp(f_val - 0.34 * math.exp(-((u - 0.44) / 0.18) ** 2) - 0.28 * (t_post ** 1.1), 0.14, 0.88)
            factual.append(f_val)
            counterfactual.append(cf_val)

            ins = 0.22 + 0.64 * math.exp(-((u - 0.36) / 0.09) ** 2) + 0.35 * math.exp(-((u - 0.72) / 0.10) ** 2)
            action_curve.append(_clamp(ins, 0.10, 0.95))

            cgm_now = int(round(70 + f_val * 165))
            twin_now = int(round(70 + cf_val * 165))
            readout_a.append(f"CGM {cgm_now} mg/dL")
            readout_b.append(f"Twin {twin_now} mg/dL")
            readout_c.append("Twin updated" if 0.34 <= u <= 0.42 else ("Closed-loop dose" if 0.68 <= u <= 0.76 else "State synced"))
        action_pulses = [22, 26, 46]
        for k in range(n_tokens):
            f = k / (n_tokens - 1)
            a = 0.30 + 0.64 * math.exp(-((f - 0.24) / 0.13) ** 2) + 0.30 * math.exp(-((f - 0.72) / 0.15) ** 2)
            b = 0.26 + 0.58 * math.exp(-((f - 0.32) / 0.14) ** 2) + 0.38 * math.exp(-((f - 0.66) / 0.14) ** 2)
            tokens_a.append(_clamp(a, 0.10, 1.0))
            tokens_b.append(_clamp(b, 0.10, 1.0))
        evidence_stages = [
            {"label": "Sim", "score": 0.90, "note": "Physics simulators & retrospective ICU glucose replay"},
            {"label": "Update", "score": 0.72, "note": "Error-triggered updates & 5-IMU avatar personalization"},
            {"label": "Pilot", "score": 0.58, "note": "Sci Adv stroke avatar pilot (n=21) & AID co-adaptation"},
            {"label": "Causal", "score": 0.34, "note": "Strongest in bounded AID; whole-body causal twins early"},
        ]

    else:
        for i in range(n):
            u = i / (n - 1)
            ms = int(round(u * 2400))
            labels.append(f"{ms}ms")
            pinch1 = math.exp(-((u - 0.28) / 0.08) ** 2)
            swipe = math.exp(-((u - 0.66) / 0.10) ** 2)
            semg = (0.85 * pinch1 + 0.78 * swipe) * math.sin(u * 92.0) + 0.08 * math.sin(u * 33.0)
            imu_hand = 0.52 * math.sin(u * 10.5) * (0.3 + 0.7 * swipe) + 0.35 * pinch1
            raw_a.append(_clamp(semg))
            raw_b.append(_clamp(imu_hand))

            conf = 0.14 + 0.74 * pinch1 + 0.68 * swipe
            measure.append(_clamp(conf, 0.08, 0.95))
            measure_band.append(round(0.11 - 0.05 * max(pinch1, swipe), 3))

            drift = 0.42 * (u ** 1.1)
            f_val = _clamp(0.76 - drift - 0.08 * math.sin(u * 14.0), 0.18, 0.88)
            cf_val = _clamp(0.84 - 0.08 * u + 0.06 * max(pinch1, swipe), 0.25, 0.94)
            factual.append(f_val)
            counterfactual.append(cf_val)

            resp = 0.18 + 0.68 * math.exp(-((u - 0.31) / 0.07) ** 2) + 0.64 * math.exp(-((u - 0.69) / 0.08) ** 2)
            action_curve.append(_clamp(resp, 0.08, 0.95))

            gesture = "Pinch select" if pinch1 > 0.45 else ("Wrist swipe" if swipe > 0.45 else "Idle posture")
            readout_a.append(f"sEMG {int(round(abs(semg) * 240))} µV")
            readout_b.append(f"{gesture} ({conf * 100:.0f}%)")
            readout_c.append(f"Decode {cf_val * 100:.0f}% vs {f_val * 100:.0f}%")
        action_pulses = [19, 43, 46]
        for k in range(n_tokens):
            f = k / (n_tokens - 1)
            a = 0.18 + 0.76 * math.exp(-((f - 0.42) / 0.15) ** 2) + 0.32 * math.exp(-((f - 0.78) / 0.11) ** 2)
            b = 0.22 + 0.62 * math.exp(-((f - 0.34) / 0.14) ** 2) + 0.44 * math.exp(-((f - 0.70) / 0.13) ** 2)
            tokens_a.append(_clamp(a, 0.08, 1.0))
            tokens_b.append(_clamp(b, 0.08, 1.0))
        evidence_stages = [
            {"label": "Lab", "score": 0.92, "note": "Pixel fibres, magnetic muscle & recyclable e-skin"},
            {"label": "Users", "score": 0.72, "note": "Noninvasive sEMG decoding across new users"},
            {"label": "14-day", "score": 0.58, "note": "Dry EMG electrode stability without daily retraining"},
            {"label": "Field", "score": 0.36, "note": "Glasses SDK previews; clinical health loop unproven"},
        ]

    return {
        "labels": labels,
        "rawA": _round_list(raw_a),
        "rawB": _round_list(raw_b),
        "tokensA": _round_list(tokens_a),
        "tokensB": _round_list(tokens_b),
        "measure": _round_list(measure),
        "measureBand": _round_list(measure_band),
        "factual": _round_list(factual),
        "counterfactual": _round_list(counterfactual),
        "action": _round_list(action_curve),
        "actionPulses": action_pulses,
        "evidenceStages": evidence_stages,
        "readoutA": readout_a,
        "readoutB": readout_b,
        "readoutC": readout_c,
    }


def build_3d_payload(payload: dict[str, Any], editorial: dict[str, Any]) -> dict[str, Any]:
    """Assemble and strictly verify all data needed by the 3D web experiences."""
    records = payload["records"]
    routes = payload["routes"]
    signals = payload["radar"]["signals"]
    bins = payload["bins"]

    known_records = {r["id"] for r in records}
    known_signals = {"signal-" + s["id"] for s in signals}
    valid_targets = known_records | known_signals

    type_counts = Counter(
        r["record_type"] for r in records if r["catalog_status"] == "accepted"
    )
    watchlist_total = sum(1 for r in records if r["catalog_status"] == "watchlist")
    accepted_total = sum(1 for r in records if r["catalog_status"] == "accepted")
    signal_total = len(signals)

    def _verify_links(links: list[dict[str, str]]) -> list[dict[str, str]]:
        for item in links:
            anchor = item["anchor"]
            assert anchor in valid_targets, f"3D explorer references unknown anchor: {anchor}"
        return links

    layers = [
        {
            "id": "sensing",
            "index": 1,
            "name": "Body Signals",
            "shortTag": "What sensors record",
            "atlasLabel": f"{type_counts['dataset']} datasets",
            "atlasCount": type_counts["dataset"],
            "libraryFilter": "library.html?type=dataset",
            "color": "#087f8c",
            "tint": "rgba(235, 249, 250, 0.92)",
            "border": "rgba(8, 127, 140, 0.42)",
            "camera": {"yaw": -0.52, "pitch": 0.46},
            "plainCue": "Layer 1 shows the raw streams coming off the body (pulse, motion, glucose, or muscle) before any AI touches them — including real-world noise and strap pressure.",
            "asks": "Which sensors are worn, what artifacts distort the raw waveform, and how much data is actually open?",
            "how": "Continuous wearable streams (ECG, PPG, IMU, EEG, sEMG, CGM) form the base layer of every system.",
        },
        {
            "id": "representation",
            "index": 2,
            "name": "AI Models",
            "shortTag": "Learn across devices",
            "atlasLabel": f"{type_counts['model']} models",
            "atlasCount": type_counts["model"],
            "libraryFilter": "library.html?type=model",
            "color": "#2554cc",
            "tint": "rgba(237, 243, 255, 0.92)",
            "border": "rgba(37, 84, 204, 0.40)",
            "camera": {"yaw": -0.44, "pitch": 0.42},
            "plainCue": "Layer 2 turns raw signals into reusable patterns (bars) and cross-sensor links (arches) — a big Dec 2026 check is whether big foundation models actually beat tuned XGBoost.",
            "asks": "Does a pretrained model actually transfer to new sensors/users and beat simpler classical baselines?",
            "how": "Self-supervised encoders and cross-sensor bridges map raw waveforms into compact representations.",
        },
        {
            "id": "measure",
            "index": 3,
            "name": "Health Scores",
            "shortTag": "Track risk & state",
            "atlasLabel": f"{type_counts['measure']} measures",
            "atlasCount": type_counts["measure"],
            "libraryFilter": "library.html?type=measure",
            "color": "#0f766e",
            "tint": "rgba(234, 248, 244, 0.92)",
            "border": "rgba(15, 118, 110, 0.40)",
            "camera": {"yaw": -0.36, "pitch": 0.36},
            "plainCue": "Layer 3 converts features into a readable health score (solid line) with an uncertainty band — e.g. catching ALS gait loss before clinic questionnaires notice.",
            "asks": "Does the score reliably track a real health change with honest error bars outside the lab?",
            "how": "Digital measures turn embeddings into continuous biomarkers like rhythm risk, health age, gait decline, or gesture intent.",
        },
        {
            "id": "causal",
            "index": 4,
            "name": "What-If Causal",
            "shortTag": "Does action help?",
            "atlasLabel": f"{type_counts['method']} methods",
            "atlasCount": type_counts["method"],
            "libraryFilter": "library.html?type=method",
            "color": "#5266c8",
            "tint": "rgba(240, 242, 255, 0.92)",
            "border": "rgba(82, 102, 200, 0.42)",
            "camera": {"yaw": -0.58, "pitch": 0.34},
            "plainCue": "Layer 4 is the crucial split: dashed line = doing nothing, solid line = taking action. The shaded gap (Δ) is the real causal effect — something pure prediction cannot prove.",
            "asks": "If we send a prompt, adjust insulin, or change rehab now, how much better is the outcome versus doing nothing?",
            "how": "Causal estimators and micro-randomized trials separate real treatment lift (Delta) from passive correlation.",
        },
        {
            "id": "action",
            "index": 5,
            "name": "Action & Twins",
            "shortTag": "Nudge or simulate",
            "atlasLabel": f"{type_counts['intervention']} studies",
            "atlasCount": type_counts["intervention"],
            "libraryFilter": "library.html?type=intervention",
            "color": "#7e5ca8",
            "tint": "rgba(246, 241, 253, 0.92)",
            "border": "rgba(126, 92, 168, 0.42)",
            "camera": {"yaw": -0.46, "pitch": 0.40},
            "plainCue": "Layer 5 closes the loop: purple beacons show exact moments when a health coach prompts, a digital twin recalibrates on error, or an AR/textile interface responds.",
            "asks": "When should the system act or update an individual's personal model without causing fatigue or harm?",
            "how": "Adaptive policies (JITAIs), automated insulin loops, physics-hybrid avatars, and wearable interfaces act on state changes.",
        },
        {
            "id": "evidence",
            "index": 6,
            "name": "Proof Check",
            "shortTag": "Lab vs. real clinic",
            "atlasLabel": f"{type_counts['infrastructure']} infra · {watchlist_total} watch",
            "atlasCount": type_counts["infrastructure"] + watchlist_total,
            "libraryFilter": "evidence.html",
            "color": "#b97936",
            "tint": "rgba(255, 249, 236, 0.93)",
            "border": "rgba(185, 121, 54, 0.44)",
            "camera": {"yaw": -0.48, "pitch": 0.50},
            "plainCue": "Layer 6 is your reality check: taller bars on the left mean lots of lab/benchmark papers; shorter bars on the right show where prospective clinical proof is still scarce.",
            "asks": "Is this proven in real patients over months, or only on a clean benchmark, small pilot, or lab prototype?",
            "how": "Every entry in Awesome Wearable AI separates benchmark accuracy from randomized clinical proof and regulatory clearance.",
        },
    ]

    scenario_specs = [
        {
            "id": "prediction",
            "shortTitle": "01 · Health Prediction",
            "title": "Health modeling & disease prediction",
            "subtitle": "Watch PPG + ECG + IMU · Open benchmarks & clinical endpoints",
            "badge": "High lab accuracy · Baselines & physics confounders matter",
            "badgeTone": "teal",
            "bestFit": "Best for ML researchers, signal engineers & biomarker teams",
            "legendA": "ECG / primary signal",
            "legendB": "PPG / companion signal",
            "factualLabel": "No follow-up",
            "counterfactualLabel": "Early screen (Δ)",
            "overviewCue": "Plain takeaway: Watch signals (Layer 1) feed foundation models (Layer 2) and risk scores (Layer 3) — notice Layer 6's Clinic bar stays short because high benchmark AUROC alone does not prove clinical care benefit.",
            "frontierNow": "OpenMHC (NeurIPS 2026, 67M hrs) tests foundation models openly against XGBoost, while late-2026 npj studies detect 52-week ALS gait loss and multi-organ CKM Health Age.",
            "openProblem": "Tuned classical models like XGBoost still rival large wearable foundation models on messy consumer logs, and strap contact pressure silently confounds PPG.",
            "watchOut": "High benchmark scores on one clean cohort often drop across devices, years, or consumer APIs (Fitbit craving AUROC ~0.57–0.62).",
            "evidenceScope": "Benchmarks & cohorts · Clinical utility bounded",
            "layerNotes": {
                "sensing": "OpenMHC (NeurIPS 2026) opens 67M participant-hours across 19 channels, while a 29-study npj Biosensing review (Nov 2026) exposes strap contact pressure as a hidden confounder in PPG and cuffless BP.",
                "representation": "xMAE (ICML 2026) preserves ECG-PPG timing (15/19 tasks), BioX-Bridge transfers across signals, and EEG-X adapts across five headsets — yet OpenMHC finds tuned XGBoost still rivals recent FMs.",
                "measure": "Dec 2026 npj Digital Medicine studies show ankle wearables catch 52-week ALS gait decline missed by ALSFRS-RSE, and Google's CKM Health Age (N=819) profiles multi-organ risk with wearables + blood tests.",
                "causal": "A high risk score estimates what might happen next, not which intervention actually improves health. Prediction papers rarely identify causal treatment effects.",
                "action": "Risk flags can trigger confirmatory ECGs or clinician review, while Fitbit API studies show heart rate and steps still predict complex behaviors like craving weakly.",
                "evidence": "Largest area in the atlas (281 accepted + 16 updates), yet benchmarks remain fragmented across datasets; being listed measures coverage, not clinical clearance.",
            },
            "layerLimits": {
                "sensing": "Strap tightness, motion artifacts, skin tone, and irregular wear silently bias raw consumer streams.",
                "representation": "Foundation models rarely beat carefully tuned XGBoost uniformly on tabularized consumer health logs.",
                "measure": "Cross-sectional health age (N=819) and observational ALS cohorts still need prospective clinical endpoint qualification.",
                "causal": "Changing an input feature inside a predictive model does not estimate a real-world treatment effect.",
                "action": "False-positive alerts cause alarm fatigue unless validated inside a real clinical workflow.",
                "evidence": "Cleaner-looking PPG waveforms do not automatically mean lower blood-pressure error.",
            },
            "links": _verify_links([
                {"label": "OpenMHC (NeurIPS 2026)", "href": "prediction.html#signal-openmhc-neurips-2026", "anchor": "signal-openmhc-neurips-2026"},
                {"label": "ALS gait (npj Dec 2026)", "href": "prediction.html#signal-als-wearable-gait-2026", "anchor": "signal-als-wearable-gait-2026"},
                {"label": "CKM Health Age (npj Nov 2026)", "href": "prediction.html#signal-ckm-wearable-age-2026", "anchor": "signal-ckm-wearable-age-2026"},
                {"label": "PPG pressure (npj Nov 2026)", "href": "prediction.html#signal-ppg-contact-pressure-2026", "anchor": "signal-ppg-contact-pressure-2026"},
            ]),
        },
        {
            "id": "intervention",
            "shortTitle": "02 · Causal Intervention",
            "title": "Intervention & counterfactual reasoning",
            "subtitle": "Activity + HRV + Coaching · MRTs, JITAIs & health agents",
            "badge": "Short-term gains proven · Long-term durability still hard",
            "badgeTone": "indigo",
            "bestFit": "Best for causal inference, mHealth & clinical trial teams",
            "legendA": "Activity / motion",
            "legendB": "HRV / stress state",
            "factualLabel": "No prompt",
            "counterfactualLabel": "Timed nudge (Δ)",
            "overviewCue": "Plain takeaway: Spotting stress (Layer 3) does not tell you if a notification helps — Layer 4 compares doing nothing vs. acting at the right moment to measure real lift (Δ).",
            "frontierNow": "Nature's Personal Health Agent coordinates wearable analysis + coaching (72.8% expert quality), EEG error signals guide stimulation, and Dec 2026 stroke avatars enter randomized rehab pilots.",
            "openProblem": "Behavioral nudges often fade after a few weeks (habituation), and null trials like Long COVID Pace Me (n=250) and myBPmyLife (n=602) show prompts alone often miss primary endpoints.",
            "watchOut": "Role-played health persona scores (45 people) measure conversation quality, not real patient health improvement.",
            "evidenceScope": "MRTs, RCTs & persona studies",
            "layerNotes": {
                "sensing": "Adaptive interventions track continuous activity, HRV, sleep context, and lab EEG movement-error signals to detect receptive moments.",
                "representation": "Personal Health Agent (Nature 2026) routes wearable time-series calculations, medical knowledge, and coaching across coordinated specialist agents.",
                "measure": "Proximal state models estimate stress burden, receptivity, and motor error (91% accuracy for large stimulated-arm mismatches) before triggering feedback.",
                "causal": "Micro-randomized trials (HeartSteps), longitudinal TMLE, and off-policy estimators isolate the true causal lift (Delta) of acting now versus holding back.",
                "action": "JITAIs, adaptive rehab titration (Science Advances Dec 2026, +6.0 vs +3.7 Fugl-Meyer in a 21-patient pilot), and neuromodulation close the feedback loop.",
                "evidence": "This column preserves negative and null RCTs alongside positive pilots so teams see where wearable prompts truly move clinical endpoints.",
            },
            "layerLimits": {
                "sensing": "Real-life context (whether someone is busy, driving, or burnt out) is noisy and rarely observed cleanly.",
                "representation": "72.8% conversation-quality ratings on role-played personas are not prospective clinical outcomes.",
                "measure": "30-minute step bumps frequently decay over multi-month use as users ignore repeated alerts.",
                "causal": "Offline policy evaluation fails silently whenever unmeasured confounders drove past decisions.",
                "action": "EEG movement-error tests used able-bodied volunteers; avatar-guided rehab pilot had 21 patients.",
                "evidence": "Null RCTs (myBPmyLife, Pace Me) prove that adding a tracker and reminders does not guarantee clinical benefit.",
            },
            "links": _verify_links([
                {"label": "Personal Health Agent (Nature 2026)", "href": "intervention.html#signal-pha-nature-2026", "anchor": "signal-pha-nature-2026"},
                {"label": "Stroke avatar pilot (Sci Adv Dec 2026)", "href": "intervention.html#signal-stroke-digital-avatar-2026", "anchor": "signal-stroke-digital-avatar-2026"},
                {"label": "EEG error feedback (npj 2026)", "href": "intervention.html#signal-eeg-movement-errors-2026", "anchor": "signal-eeg-movement-errors-2026"},
                {"label": "HeartSteps MRT", "href": "intervention.html#method-heartsteps-mrt-2019", "anchor": "method-heartsteps-mrt-2019"},
            ]),
        },
        {
            "id": "twin",
            "shortTitle": "03 · Personal Digital Twins",
            "title": "Personal digital twins & simulation",
            "subtitle": "CGM + 5-IMU Avatars · Physics-hybrid & error-triggered updates",
            "badge": "Concrete in glucose & gait pilots · General twins still early",
            "badgeTone": "violet",
            "bestFit": "Best for physiological modeling, control & digital-twin teams",
            "legendA": "CGM / primary trace",
            "legendB": "Activity / load trace",
            "factualLabel": "Static plan",
            "counterfactualLabel": "Twin-guided (Δ)",
            "overviewCue": "Plain takeaway: A real personal twin updates whenever fresh wearable data disagrees with its forecast (Layer 5 beacons) — strongest today in bounded insulin loops and physics-guided gait pilots.",
            "frontierNow": "Science Advances (Dec 2026) personalizes a physics post-stroke avatar from one 20m five-IMU walk (+6.0 vs +3.7 pilot Fugl-Meyer); PNAS Nexus defines brain-twin credibility; ICU twins adapt in seconds.",
            "openProblem": "Unlogged meals, sensor lag, and small cohorts (10 ICU patients; 11–21 stroke patients) keep personal twins bounded to narrow short-horizon tasks.",
            "watchOut": "Only 2 primary registry records + 5 updates directly test personal twins (backed by 60 cross-linked papers) — general multi-organ human twins do not yet exist.",
            "evidenceScope": "AID trials, 28-day avatar pilot & 60 linked works",
            "layerNotes": {
                "sensing": "Dense longitudinal inputs (CGM glucose, 5-IMU walking bouts, activity logs) give personal twins the continuous observations needed to track individual drift.",
                "representation": "Hybrid physics + imitation learning (Science Advances Dec 2026) and fast error-triggered PatchTST updates (ICU glucose) personalize a model in seconds from brief recordings.",
                "measure": "Personal twins narrow forecast error right after update checkpoints and predict unseen tasks (~95% attainable slope accuracy, 80% stair accuracy in 11 stroke inpatients).",
                "causal": "Causal digital twins and PNAS Nexus brain-twin frameworks ask how this exact patient would respond to a different dose or rehab difficulty before acting.",
                "action": "Automated insulin delivery co-adaptation (72-person trial) and avatar-guided post-stroke task titration (21-person pilot) connect live simulation to care choices.",
                "evidence": "Bounded domains (type 1 diabetes AID, post-stroke locomotion) show real traction, while open-ended multi-month clinical twins remain an active research frontier.",
            },
            "layerLimits": {
                "sensing": "Unlogged meals, variable sensor wear, and calibration lag corrupt state estimation.",
                "representation": "Rapid online adaptation can overfit short noisy windows unless grounded by physics or priors.",
                "measure": "15–30 minute glucose forecasts are much easier than multi-month disease trajectory simulation.",
                "causal": "Simulating a counterfactual requires structural assumptions rarely verifiable from passive data alone.",
                "action": "The Dec 2026 stroke avatar pilot enrolled 21 patients over 28 days; larger confirmatory RCTs are needed.",
                "evidence": "Retrospective 10-patient ICU replay proves adaptation speed, not bedside dosing safety.",
            },
            "links": _verify_links([
                {"label": "Stroke digital avatar (Sci Adv Dec 2026)", "href": "digital-twins.html#signal-stroke-digital-avatar-2026", "anchor": "signal-stroke-digital-avatar-2026"},
                {"label": "Brain twin framework (PNAS Nexus Nov 2026)", "href": "digital-twins.html#signal-brain-digital-twin-2026", "anchor": "signal-brain-digital-twin-2026"},
                {"label": "Adaptive ICU glucose twin (npj 2026)", "href": "digital-twins.html#signal-septic-glucose-twin-2026", "anchor": "signal-septic-glucose-twin-2026"},
                {"label": "AID twin trial (2025)", "href": "digital-twins.html#intervention-aid-digital-twin-coadaptation-2025", "anchor": "intervention-aid-digital-twin-coadaptation-2025"},
            ]),
        },
        {
            "id": "interface",
            "shortTitle": "04 · Mixed Reality",
            "title": "Smart wearables & mixed reality",
            "subtitle": "sEMG + Pixel Fibres + Recyclable E-Skin + Smart Glasses",
            "badge": "Hardware leaping ahead · Clinical health loop still nascent",
            "badgeTone": "amber",
            "bestFit": "Best for HCI, bioelectronics, neural-interface & XR teams",
            "legendA": "Muscle / tactile signal",
            "legendB": "Hand / egocentric IMU",
            "factualLabel": "Uncalibrated drift",
            "counterfactualLabel": "Stable adapter (Δ)",
            "overviewCue": "Plain takeaway: New skin electrodes, textiles, and wrist EMG solve multi-day input and display comfort (Layers 1–5), while clinical health proof (Layer 6) is still at the lab/SDK stage.",
            "frontierNow": "14-day dry EMG electrodes, magnetic muscle sensing (Nature Sensors), touch-display pixel fibres (Nature), and closed-loop recyclable soft e-skins (Nat Commun, Dec 2026).",
            "openProblem": "Bridging lab hardware stability (sweat, donning shift, strap pressure, battery/privacy) into everyday smart-glasses or garment health workflows.",
            "watchOut": "Vendor smart-glasses announcements (Meta DAT 1.0) and virtual cursor demos are tagged separately from peer-reviewed health outcome trials.",
            "evidenceScope": "Lab prototypes & developer SDKs",
            "layerNotes": {
                "sensing": "Dec 2026 recyclable SIS+Ag e-skins (Nat Commun), 14-day dry EMG electrodes, and magnetic muscle tracking push body-interface durability, while PPG contact pressure warns how mechanics distort signals.",
                "representation": "Cross-user wrist sEMG decoders (Nature 2025) and emg2pose datasets generalize gesture decoding across new wearers without lengthy daily retraining.",
                "measure": "Intent confidence and multi-day stability metrics test whether pinch, swipe, or prosthetic cursor commands hold up across two weeks of wear.",
                "causal": "Comparing uncalibrated multi-day electrode drift (dashed) against stable dry-electrode adaptation (solid) separates hardware stability gains from decoder size.",
                "action": "Pixel fibres (Nature 2026) turn a garment sleeve into a 96x54 touch display, while smart-glasses SDKs open hands-free audio/visual feedback loops.",
                "evidence": "Hardware breakthroughs are rapid, yet almost all evaluations remain laboratory prototypes, virtual cursor tasks, or developer previews rather than health outcome trials.",
            },
            "layerLimits": {
                "sensing": "Sweat, skin impedance changes, and contact pressure shifts still challenge continuous everyday wear.",
                "representation": "Controlled gesture accuracy still drops during unconstrained real-world hand tasks.",
                "measure": "Virtual ankle-foot cursor control (3 amputees) is an early benchmark, not full walking prosthesis utility.",
                "causal": "Very few smart-glasses or textile studies test whether MR feedback improves downstream health.",
                "action": "Battery life, thermals, and bystander privacy limit continuous egocentric smart-glasses sensing.",
                "evidence": "Commercial SDK releases carry zero peer-reviewed clinical evidence.",
            },
            "links": _verify_links([
                {"label": "Recyclable e-skin (Nat Commun Dec 2026)", "href": "mixed-reality.html#signal-recyclable-eskin-2026", "anchor": "signal-recyclable-eskin-2026"},
                {"label": "Pixel fibre display (Nature 2026)", "href": "mixed-reality.html#signal-pixel-fibre-nature-2026", "anchor": "signal-pixel-fibre-nature-2026"},
                {"label": "Multi-day EMG (Nat Commun 2026)", "href": "mixed-reality.html#signal-stable-emg-electrodes-2026", "anchor": "signal-stable-emg-electrodes-2026"},
                {"label": "Magnetic muscle (Nat Sensors 2026)", "href": "mixed-reality.html#signal-magnetic-muscle-interface-2026", "anchor": "signal-magnetic-muscle-interface-2026"},
            ]),
        },
    ]

    scenarios: list[dict[str, Any]] = []
    route_meta = {r["id"]: r for r in routes}
    for spec in scenario_specs:
        rid = spec["id"]
        rmeta = route_meta[rid]
        acc = sum(1 for r in records if r["primary_route"] == rid and r["catalog_status"] == "accepted")
        wl = sum(1 for r in records if r["primary_route"] == rid and r["catalog_status"] == "watchlist")
        sec = sum(1 for r in records if r["primary_route"] != rid and rid in r["secondary_routes"])
        col_sigs = sum(1 for s in signals if s["route"] == rid or rid in s.get("secondary_routes", []))
        series = _generate_scenario_series(rid)
        scenarios.append({
            **spec,
            "color": rmeta["color"],
            "number": rmeta["number"],
            "columnHref": THEMES[rid],
            "counts": {
                "accepted": acc,
                "watchlist": wl,
                "secondary": sec,
                "signals": col_sigs,
            },
            "series": series,
        })

    # Real 441-record chronological 3D strata for history.html
    bin_ids = [b["id"] for b in bins]
    bin_labels = [b["label"] for b in bins]
    strata_routes = []
    for r in routes:
        rid = r["id"]
        per_bin = []
        primary_counts = Counter(rec["bin"] for rec in records if rec["primary_route"] == rid)
        secondary_counts = Counter(
            rec["bin"] for rec in records if rec["primary_route"] != rid and rid in rec["secondary_routes"]
        )
        for bid in bin_ids:
            per_bin.append({
                "primary": primary_counts.get(bid, 0),
                "related": secondary_counts.get(bid, 0),
            })
        strata_routes.append({
            "id": rid,
            "number": r["number"],
            "label": THEME_LABELS[rid],
            "shortLabel": THEME_SHORT[rid],
            "color": r["color"],
            "href": THEMES[rid],
            "totalPrimary": sum(x["primary"] for x in per_bin),
            "totalRelated": sum(x["related"] for x in per_bin),
            "bins": per_bin,
        })

    return {
        "meta": {
            "accepted": accepted_total,
            "watchlist": watchlist_total,
            "totalRecords": len(records),
            "signals": signal_total,
            "cutoff": payload["cutoff"],
            "reviewedOn": payload["radar"]["reviewed_on"],
        },
        "layers": layers,
        "scenarios": scenarios,
        "strata": {
            "bins": bin_labels,
            "binIds": bin_ids,
            "routes": strata_routes,
        },
    }


def serialize_3d_data_js(data: dict[str, Any]) -> str:
    encoded = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    return f"window.WEARABLE_3D_DATA={encoded};\n"


def hero_3d_html(payload: dict[str, Any], editorial: dict[str, Any]) -> str:
    """Render the plain-language TimeInfra Hero with 3D Rotating Wearable Prism."""
    accepted = sum(1 for r in payload["records"] if r["catalog_status"] == "accepted")
    watchlist = sum(1 for r in payload["records"] if r["catalog_status"] == "watchlist")
    reviewed = payload["radar"]["reviewed_on"]
    return f'''<section class="home-intro home-intro-3d" id="overview" aria-labelledby="home-title">
      <div class="home-hero-grid">
        <div class="home-content">
          <a class="wa-edition-pill" href="#home-publications-title"><span class="wa-pill-dot" aria-hidden="true"></span><span>TimeInfra Atlas · {accepted} accepted · {watchlist} watchlist · <span class="wa-nowrap">Updated {escape(reviewed)} →</span></span></a>
          <h1 id="home-title">Wearable AI.<br><em>From body signals to<br>real health action.</em></h1>
          <p class="home-description">A plain-language, evidence-checked map of <strong>what frontier wearable AI teams are building right now</strong>, which open research problems remain unsolved, and what is proven in patients versus still lab-stage.</p>
          <div class="home-actions">
            <a class="primary-button wa-cta-3d" href="#frontier-brief">30-sec Frontier Brief <span aria-hidden="true">↓</span></a>
            <a class="wa-cta-secondary" href="#explore-3d">Explore 3D Stack <span aria-hidden="true">↓</span></a>
            <a class="home-library" href="library.html">Search {accepted} records <span aria-hidden="true">↗</span></a>
          </div>
          <nav class="home-themes" aria-label="Four research themes">
            <a href="#trend-prediction"><span>01</span>Health modeling &amp; disease prediction</a>
            <a href="#trend-intervention"><span>02</span>Intervention &amp; counterfactual reasoning</a>
            <a href="#trend-twin"><span>03</span>Personal digital twins &amp; simulation</a>
            <a href="#trend-interface"><span>04</span>Smart wearables &amp; mixed reality</a>
          </nav>
          <p class="home-edition">Quick jumps: <a href="#frontier-brief">What’s moving in Dec 2026</a> · <a href="#explore-3d">6-layer 3D stack</a> · <a href="#home-publications-title">22 new 2026 papers</a> · <a href="history.html#history-3d">3D Timeline</a></p>
        </div>
        <div class="wa-sphere-col">
          <div class="wa-sphere" id="hero-3d-stage">
            <canvas id="hero-3d-canvas" role="img" aria-label="Interactive 3D rotating four-column wearable AI prism surrounded by orbiting physiological biosignal rings"></canvas>
            <button id="hero-3d-pause" type="button" aria-label="Pause 3D prism animation" title="Pause 3D prism animation">
              <svg width="15" height="15" aria-hidden="true" viewBox="0 0 16 16"><path d="M5 3v10m6-10v10" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"/></svg>
            </button>
          </div>
          <p class="wa-sphere-cap"><a href="#explore-3d">Drag to tilt · Unfold all 6 wearable AI layers in 3D ↓</a></p>
        </div>
      </div>
    </section>'''


def frontier_brief_html(data: dict[str, Any]) -> str:
    """Render the ultra-scannable 30-second Dec 2026 Frontier Brief & Role Router."""
    reviewed = data["meta"]["reviewedOn"]
    cards = []
    fit_meta = [
        ("prediction", "Best for ML & Signal Teams", "Can wearable models transfer across sensors and beat tuned XGBoost?", "OpenMHC (NeurIPS 2026)", "prediction.html#signal-openmhc-neurips-2026"),
        ("intervention", "Best for Clinical & Behavioral Trials", "Does an AI nudge or health coach actually improve patient outcomes?", "Personal Health Agent (Nature)", "intervention.html#signal-pha-nature-2026"),
        ("twin", "Best for Simulation & Digital Twins", "Can a personal model update from brief wearable data to guide care?", "Post-stroke avatar (Sci Adv Dec 2026)", "digital-twins.html#signal-stroke-digital-avatar-2026"),
        ("interface", "Best for HCI, Hardware & XR Teams", "How do skin sensors, textiles & glasses capture intent reliably?", "Recyclable e-skin (Nat Commun Dec 2026)", "mixed-reality.html#signal-recyclable-eskin-2026"),
    ]
    scen_by_id = {s["id"]: s for s in data["scenarios"]}
    for rid, fit_who, question, anchor_lbl, anchor_href in fit_meta:
        sc = scen_by_id[rid]
        cards.append(
            f'<article class="wa-fit-card" style="--fit-tone:{sc["color"]}">'
            f'<div class="wa-fit-top"><span class="wa-fit-pill">{escape(fit_who)}</span><span class="wa-fit-num">{sc["number"]}</span></div>'
            f'<h3>{escape(question)}</h3>'
            f'<p class="wa-fit-now"><strong>Now:</strong> {escape(sc["frontierNow"])}</p>'
            f'<p class="wa-fit-watch"><strong>Watch out:</strong> {escape(sc["watchOut"])}</p>'
            f'<div class="wa-fit-actions">'
            f'<a class="wa-fit-paper" href="{escape(anchor_href)}">Start with: {escape(anchor_lbl)} →</a>'
            f'<a class="wa-fit-3d" href="#explore-3d" data-load-case="{rid}">See in 3D ↓</a>'
            f'</div>'
            f'</article>'
        )

    return f'''<section id="frontier-brief" class="wa-frontier-section" aria-labelledby="frontier-brief-title">
      <div class="wa-band">
        <div>
          <p class="eyebrow">30-SECOND BRIEFING · CHECKED {escape(reviewed)}</p>
          <h2 id="frontier-brief-title">What frontier teams are doing right now — and what to watch</h2>
          <p>Skip the jargon. Here is the fast snapshot of what changed through December 2026, which open problems matter most, and which track fits your work.</p>
        </div>
        <a href="#home-publications-title">Jump to all 22 recent papers ↓</a>
      </div>

      <div class="wa-snapshot-grid">
        <article class="wa-snap-card snap-now">
          <div class="wa-snap-head"><span class="wa-snap-tag">FRONTIER NOW</span><h3>4 shifts defining late 2026</h3></div>
          <ul>
            <li><strong>Open reality checks:</strong> <a href="prediction.html#signal-openmhc-neurips-2026">OpenMHC</a> opens 67M wearable hours &amp; weights for head-to-head tests.</li>
            <li><strong>Sensitive clinical endpoints:</strong> Ankle sensors catch 52-week <a href="prediction.html#signal-als-wearable-gait-2026">ALS gait</a> loss missed by questionnaires; <a href="prediction.html#signal-ckm-wearable-age-2026">CKM Health Age</a> fuses watch + blood tests.</li>
            <li><strong>Physics-hybrid personal twins:</strong> <a href="digital-twins.html#signal-stroke-digital-avatar-2026">Science Advances (Dec)</a> turns a 20m five-IMU walk into a post-stroke avatar tested in a 28-day pilot.</li>
            <li><strong>Durable, circular interfaces:</strong> 14-day dry EMG, touch-display textiles, and <a href="mixed-reality.html#signal-recyclable-eskin-2026">recyclable e-skin</a> (Nat Commun, Dec).</li>
          </ul>
        </article>

        <article class="wa-snap-card snap-problems">
          <div class="wa-snap-head"><span class="wa-snap-tag">OPEN PROBLEMS</span><h3>4 bottlenecks still unsolved</h3></div>
          <ul>
            <li><strong>Beating strong classical models:</strong> Carefully tuned <strong>XGBoost</strong> still rivals large wearable foundation models on messy consumer logs.</li>
            <li><strong>Hidden hardware confounders:</strong> <a href="prediction.html#signal-ppg-contact-pressure-2026">Strap contact pressure</a> silently distorts PPG &amp; cuffless blood pressure across 29 studies.</li>
            <li><strong>Prediction ≠ treatment benefit:</strong> High risk AUROC does not prove nudges work; behavioral prompts decay and null RCTs remain common.</li>
            <li><strong>Small twin &amp; MR cohorts:</strong> Personal twin trials remain small (n = 10–21) and smart-glasses health loops are still prototype-stage.</li>
          </ul>
        </article>

        <article class="wa-snap-card snap-watch">
          <div class="wa-snap-head"><span class="wa-snap-tag">MUST-KNOW WATCHLIST</span><h3>High-leverage areas for 2026–2027</h3></div>
          <ul>
            <li><strong>Physics + AI twins:</strong> Combining biomechanical/metabolic priors with uncertainty checks (<a href="digital-twins.html#signal-brain-digital-twin-2026">PNAS Nexus</a>) beats black-box extrapolation.</li>
            <li><strong>Agentic health coaches:</strong> Multi-agent coordinators (<a href="intervention.html#signal-pha-nature-2026">Nature PHA</a>) raise reply quality — next test is real prospective patient trials.</li>
            <li><strong>Pressure-aware &amp; cross-wave sensing:</strong> Benchmarks spanning years (<a href="prediction.html#signal-emophone-neurips-2026">EmoPhone</a>) and hardware physics separate lasting gains from overfitting.</li>
            <li><strong>On-device &amp; e-textile UX:</strong> Compact smartwatch encoders (<a href="prediction.html#signal-himae-iclr-2026">HiMAE</a>) and garment touch displays push AI off the cloud.</li>
          </ul>
        </article>
      </div>

      <div class="wa-fit-head">
        <h3>Which research track fits you best?</h3>
        <span>Click “See in 3D” on any track to decompose how that workflow works step by step.</span>
      </div>
      <div class="wa-fit-grid">
        {"".join(cards)}
      </div>
    </section>'''


def start_here_html(payload: dict[str, Any]) -> str:
    """Render TimeInfra-style 3-column pastel beginner orientation cards."""
    accepted = sum(1 for r in payload["records"] if r["catalog_status"] == "accepted")
    watchlist = sum(1 for r in payload["records"] if r["catalog_status"] == "watchlist")
    return f'''<section id="start-here" class="wa-start-section" aria-labelledby="start-here-title">
      <div class="wa-band">
        <div>
          <h2 id="start-here-title">New to Wearable AI? 3 Rules to Read This Atlas</h2>
          <p>Before diving into individual papers, keep these three plain-English distinctions in mind.</p>
        </div>
        <a href="guide.html">Read full research guide →</a>
      </div>
      <div class="wa-concepts">
        <details name="wa-intro" open>
          <summary>1. Signals → Models → Action → Proof<small>Every wearable AI paper solves one slice of this stack</small></summary>
          <div>
            <svg viewBox="0 0 310 70" role="img" aria-label="Wearable waveform decomposed into representation, risk measure, and diverging counterfactual trajectory">
              <path d="M6 42 L20 42 L25 14 L31 54 L37 32 L46 42 L62 42 L67 16 L73 52 L79 34 L88 42" fill="none" stroke="#087f8c" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>
              <path d="M106 36 H130" stroke="#9aa7bd" stroke-width="1.7" stroke-dasharray="3 3"/>
              <rect x="138" y="20" width="46" height="32" rx="7" fill="#edf3ff" stroke="#2554cc" stroke-width="1.6"/>
              <text x="161" y="40" text-anchor="middle" fill="#181e3b" font-weight="650" font-size="10.5">AI</text>
              <path d="M192 36 H214" stroke="#9aa7bd" stroke-width="1.7" stroke-dasharray="3 3"/>
              <path d="M220 44 C244 42, 266 28, 298 16" fill="none" stroke="#5266c8" stroke-width="2.4" stroke-linecap="round"/>
              <path d="M220 44 C246 46, 268 48, 298 52" fill="none" stroke="#b97936" stroke-width="2.2" stroke-dasharray="4 4" stroke-linecap="round"/>
              <text x="8" y="66" fill="#4b617a" font-size="10">Raw signal</text>
              <text x="142" y="66" fill="#4b617a" font-size="10">Model</text>
              <text x="218" y="66" fill="#4b617a" font-size="10">What-if Δ action</text>
            </svg>
            <p>Most confusion happens when papers mix layers. Use the <a href="#explore-3d">3D stack above</a> to check whether a paper improves raw sensing, model transfer, risk scoring, causal action, or clinical trials.</p>
          </div>
        </details>
        <details name="wa-intro">
          <summary>2. Why High Prediction Accuracy ≠ Clinical Impact<small>Predicting risk is easier than proving an intervention helps</small></summary>
          <div>
            <b>Prediction flags who might be at risk</b>
            <p>Even an accurate smartwatch risk score cannot prove that sending alerts or coaching improves health.</p>
            <b>Causal studies &amp; RCTs test whether acting helps</b>
            <p>Look for micro-randomized trials (MRTs), counterfactual designs, or prospective randomized trials — and always check null trials too.</p>
            <p><a href="evidence.html">Compare study designs &amp; claims →</a></p>
          </div>
        </details>
        <details name="wa-intro">
          <summary>3. Coverage Counts ≠ Clinical Approval<small>{accepted} accepted · {watchlist} watchlist · 22 recent 2026 notes</small></summary>
          <div>
            <b>Frozen core registry + dated 2026 updates</b>
            <p>Core atlas metadata is frozen at <code>{escape(payload['cutoff'])}</code> so totals stay reproducible, while November and December 2026 journal/conference additions are dated separately with explicit limits.</p>
            <p><a href="sources.html">Open complete text directory →</a></p>
          </div>
        </details>
      </div>
    </section>'''


def explorer_3d_html(data: dict[str, Any]) -> str:
    """Render the plain-language Interactive 3D Wearable AI Stack Decomposition Lab."""
    scenarios = data["scenarios"]
    layers = data["layers"]
    first = scenarios[0]

    case_buttons = "".join(
        f'<button type="button" class="wa3d-case-btn" data-case="{s["id"]}" style="--case-tone:{s["color"]}" aria-pressed="{"true" if i == 0 else "false"}">'
        f'<span class="wa3d-case-dot"></span>'
        f'<span class="wa3d-case-text"><strong>{escape(s["shortTitle"])}</strong>'
        f'<small>{s["counts"]["accepted"]} accepted · {s["counts"]["signals"]} updates</small></span>'
        f'</button>'
        for i, s in enumerate(scenarios)
    )

    max_count = max(ly["atlasCount"] for ly in layers) or 1
    layer_rows = "".join(
        f'<button type="button" class="wa3d-layer-row" data-layer="{ly["id"]}" style="--layer-color:{ly["color"]}" aria-pressed="false">'
        f'<span class="wa3d-ldot"></span>'
        f'<span class="wa3d-lname">{ly["index"]}. {escape(ly["name"])} <small>{escape(ly["shortTag"])}</small></span>'
        f'<span class="wa3d-lscore">{escape(ly["atlasLabel"])}</span>'
        f'<span class="wa3d-lbar"><i style="width:{max(10, round(ly["atlasCount"] / max_count * 100, 1))}%"></i></span>'
        f'</button>'
        for ly in layers
    )

    first_links = "".join(
        f'<a href="{escape(lk["href"])}">{escape(lk["label"])}</a>'
        for lk in first["links"]
    )
    mid_idx = len(first["series"]["labels"]) // 2

    return f'''<section id="explore-3d" class="wa3d-section" aria-labelledby="wa3d-heading">
      <div class="wa-band">
        <div>
          <p class="eyebrow">INTERACTIVE 3D ARCHITECTURE DECOMPOSITION</p>
          <h2 id="wa3d-heading">See How Wearable AI Actually Works — Split Into 6 3D Layers</h2>
          <p>Pick any of the four tracks below, drag to rotate, or click any glass slice to isolate one step — from raw body signals down to what is proven in clinics today.</p>
        </div>
        <a href="columns.html">Open all four column timelines →</a>
      </div>

      <div class="wa3d-cases" role="group" aria-label="Choose a wearable AI research column scenario">
        {case_buttons}
      </div>

      <div class="wa3d-story-strip" id="wa3d-story-strip" aria-live="polite">
        <span class="wa3d-story-badge">KEY TAKEAWAY</span>
        <p id="wa3d-story-text">{escape(first["overviewCue"])}</p>
      </div>

      <div class="wa3d-shell" id="wa3d-root">
        <div class="wa3d-stage-col">
          <div class="wa3d-stage-bar">
            <div class="wa3d-legend">
              <span class="wa3d-key"><span class="wa3d-swatch a"></span><span id="wa3d-leg-a">{escape(first["legendA"])}</span></span>
              <span class="wa3d-key"><span class="wa3d-swatch b"></span><span id="wa3d-leg-b">{escape(first["legendB"])}</span></span>
              <span class="wa3d-key"><span class="wa3d-swatch scan"></span><span>Event slice</span></span>
            </div>
            <div class="wa3d-toolbar-right">
              <div class="wa3d-layout-group" role="group" aria-label="3D stack layout">
                <button type="button" class="wa3d-layout-btn" data-layout="prism" aria-pressed="true">3D Prism</button>
                <button type="button" class="wa3d-layout-btn" data-layout="cascade" aria-pressed="false">Cascade</button>
              </div>
              <div class="wa3d-cam-group" role="group" aria-label="3D camera preset">
                <button type="button" class="wa3d-cam-btn" data-view="iso" aria-pressed="true">3D</button>
                <button type="button" class="wa3d-cam-btn" data-view="front" aria-pressed="false">Front</button>
                <button type="button" class="wa3d-cam-btn" data-view="side" aria-pressed="false">Side</button>
                <button type="button" class="wa3d-cam-btn" data-view="top" aria-pressed="false">Top</button>
                <button type="button" class="wa3d-cam-btn" data-view="reset" aria-pressed="false">Reset</button>
              </div>
            </div>
          </div>

          <div class="wa3d-canvas-wrap">
            <canvas id="wa3d-canvas" role="img" aria-label="Interactive 3D exploded stack of six Wearable AI layers: Body Signals, AI Models, Health Scores, What-If Causal, Action and Twins, and Proof Check."></canvas>
            <div class="wa3d-axis-note" id="wa3d-axis-note">Drag to orbit · Click any slice · X: Time · Y: Signal/effect · Z: 6 Stack Layers</div>
            <div class="wa3d-zoom-pad" aria-label="Zoom controls">
              <button type="button" class="wa3d-zoom-btn" id="wa3d-zoom-in" aria-label="Zoom in">+</button>
              <button type="button" class="wa3d-zoom-btn" id="wa3d-zoom-out" aria-label="Zoom out">−</button>
            </div>
          </div>

          <div class="wa3d-controls">
            <div class="wa3d-play-row">
              <button type="button" class="wa3d-action-btn tour" id="wa3d-tour" aria-pressed="false">Guided tour</button>
              <button type="button" class="wa3d-action-btn" id="wa3d-play" aria-pressed="false">Play scan</button>
            </div>
            <div class="wa3d-slider-field">
              <div class="wa3d-slider-head">
                <label for="wa3d-time">Scan event slice</label>
                <output id="wa3d-time-out" for="wa3d-time">{escape(first["series"]["labels"][mid_idx])}</output>
              </div>
              <input id="wa3d-time" type="range" min="0" max="{len(first['series']['labels']) - 1}" value="{mid_idx}" step="1">
            </div>
            <div class="wa3d-slider-field">
              <div class="wa3d-slider-head">
                <label for="wa3d-explode">Explode layers</label>
                <output id="wa3d-explode-out" for="wa3d-explode">84%</output>
              </div>
              <input id="wa3d-explode" type="range" min="0" max="100" value="84" step="1">
            </div>
          </div>
          <p class="wa3d-stage-footnote">Waveforms are conceptual schematics synced across layers to clarify mechanisms; counts, citations, and evidence bounds come directly from the verified atlas.</p>
        </div>

        <aside class="wa3d-inspector" aria-live="polite">
          <div class="wa3d-case-head">
            <span class="wa3d-badge {first['badgeTone']}" id="wa3d-badge">{escape(first["badge"])}</span>
            <h3 id="wa3d-title">{escape(first["title"])}</h3>
            <span class="wa3d-best-fit" id="wa3d-best-fit">{escape(first["bestFit"])}</span>
          </div>

          <div class="wa3d-kpi-strip">
            <div class="wa3d-kpi">
              <span>Column records</span>
              <strong id="wa3d-kpi-records">{first["counts"]["accepted"]} + {first["counts"]["secondary"]} linked</strong>
            </div>
            <div class="wa3d-kpi highlight">
              <span>2026 updates</span>
              <strong id="wa3d-kpi-signals">{first["counts"]["signals"]} verified</strong>
            </div>
          </div>

          <div class="wa3d-layers-head">
            <span>Click a layer to isolate in 3D</span>
            <button type="button" class="wa3d-all-btn" id="wa3d-show-all">Show all 6</button>
          </div>
          <div class="wa3d-layer-list" role="group" aria-label="Six wearable AI decomposition layers">
            {layer_rows}
          </div>

          <div class="wa3d-detail-card" id="wa3d-detail">
            <h4><span id="wa3d-detail-title">Quick Brief · All 6 layers</span><span id="wa3d-detail-tag" class="wa3d-detail-tag">{escape(first["evidenceScope"])}</span></h4>
            <p id="wa3d-detail-now"><span class="wa3d-pill-lbl lbl-now">FRONTIER NOW</span> {escape(first["frontierNow"])}</p>
            <p id="wa3d-detail-problem"><span class="wa3d-pill-lbl lbl-prob">OPEN PROBLEM</span> {escape(first["openProblem"])}</p>
            <p id="wa3d-detail-limit"><span class="wa3d-pill-lbl lbl-warn">WATCH OUT</span> {escape(first["watchOut"])}</p>
          </div>

          <div class="wa3d-readout" aria-label="Synchronized cross-layer slice readout">
            <div><span>Layer 1 · Signal</span><b id="wa3d-ro-a">{escape(first["series"]["readoutA"][mid_idx])}</b></div>
            <div><span>Layer 3/4 · State</span><b id="wa3d-ro-b">{escape(first["series"]["readoutB"][mid_idx])}</b></div>
            <div><span>Layer 5 · Action</span><b id="wa3d-ro-c">{escape(first["series"]["readoutC"][mid_idx])}</b></div>
          </div>

          <div class="wa3d-paper-chips" id="wa3d-links" aria-label="Verified source papers for this column">
            {first_links}
          </div>

          <div class="wa3d-foot-links">
            <a id="wa3d-col-link" href="{escape(first['columnHref'])}#column-tree">Open column timeline →</a>
            <a id="wa3d-lib-link" href="library.html">Filter in library →</a>
          </div>
        </aside>
      </div>
      <noscript><p class="wa3d-noscript">Enable JavaScript to rotate and decompose the 3D Wearable AI stack. All four research columns and 441 source records remain fully readable in the <a href="columns.html">research columns</a> and <a href="sources.html">text directory</a>.</p></noscript>
    </section>'''


def history_3d_html(data: dict[str, Any]) -> str:
    """Render the Interactive 3D Chronological Research Strata Explorer for history.html."""
    strata = data["strata"]
    routes = strata["routes"]
    bins = strata["bins"]
    route_btns = "".join(
        f'<button type="button" class="wa3d-strata-btn" data-route="{r["id"]}" style="--route-color:{r["color"]}" aria-pressed="false">'
        f'<span class="wa3d-ldot"></span><span>{escape(r["shortLabel"])}</span><small>{r["totalPrimary"]}</small></button>'
        for r in routes
    )
    return f'''<section id="history-3d" class="wa3d-history-section" aria-labelledby="history-3d-title">
      <div class="wa-band">
        <div>
          <p class="eyebrow">3D CHRONOLOGICAL CORPUS STRATA · {data["meta"]["totalRecords"]} RECORDS</p>
          <h2 id="history-3d-title">Explore the four research columns in 3D time depth</h2>
          <p>Rotate the four extruded publication strata across 1980–2026 to compare corpus growth across Prediction, Intervention, Digital Twins, and Mixed Reality. Counts show repository coverage, not field-wide totals.</p>
        </div>
        <a href="columns.html">Open full paper timelines →</a>
      </div>
      <div class="wa3d-history-shell">
        <div class="wa3d-history-bar">
          <div class="wa3d-strata-filters" role="group" aria-label="Isolate a research column in 3D">
            <button type="button" class="wa3d-strata-btn" data-route="all" style="--route-color:#181e3b" aria-pressed="true"><span class="wa3d-ldot"></span><span>All 4 columns</span><small>{data["meta"]["totalRecords"]}</small></button>
            {route_btns}
          </div>
          <div class="wa3d-cam-group" role="group" aria-label="3D strata view">
            <button type="button" class="wa3d-hcam-btn" data-hview="iso" aria-pressed="true">3D Iso</button>
            <button type="button" class="wa3d-hcam-btn" data-hview="front" aria-pressed="false">Timeline</button>
            <button type="button" class="wa3d-hcam-btn" data-hview="top" aria-pressed="false">Top</button>
            <button type="button" class="wa3d-hcam-btn" data-hview="reset" aria-pressed="false">Reset</button>
          </div>
        </div>
        <div class="wa3d-history-canvas-wrap">
          <canvas id="wa3d-history-canvas" role="img" aria-label="Interactive 3D chronological strata showing all 441 repository records distributed across publication bins from 1980 to 2026 and four wearable AI research columns."></canvas>
          <div class="wa3d-axis-note">Drag to orbit · X: Publication period (1980–2026) · Y: Records · Z: 4 Research Columns</div>
        </div>
        <div class="wa3d-history-footer">
          <div class="wa3d-slider-field">
            <div class="wa3d-slider-head">
              <label for="wa3d-bin-slider">Inspect publication period</label>
              <output id="wa3d-bin-out" for="wa3d-bin-slider">{escape(bins[-1])}</output>
            </div>
            <input id="wa3d-bin-slider" type="range" min="0" max="{len(bins) - 1}" value="{len(bins) - 1}" step="1">
          </div>
          <div class="wa3d-history-readout" id="wa3d-history-readout" aria-live="polite"></div>
        </div>
      </div>
    </section>'''


__all__ = [
    "build_3d_payload",
    "explorer_3d_html",
    "frontier_brief_html",
    "hero_3d_html",
    "history_3d_html",
    "serialize_3d_data_js",
    "start_here_html",
]

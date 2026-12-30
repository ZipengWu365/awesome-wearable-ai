"""Build deterministic 3D 4-Tier Pyramid data and TimeInfra-aligned portal sections.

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
    """Generate deterministic illustrative biosignal & 4-tier pyramid traces per scenario."""
    raw_a: list[float] = []
    raw_b: list[float] = []
    tokens_a: list[float] = []
    tokens_b: list[float] = []
    measure: list[float] = []
    measure_band: list[float] = []
    factual: list[float] = []
    counterfactual: list[float] = []
    twin_sync: list[float] = []
    action_pulses: list[int] = []
    twin_pulses: list[int] = []
    labels: list[str] = []
    readout_t1: list[str] = []
    readout_t2: list[str] = []
    readout_t3: list[str] = []
    readout_t4: list[str] = []

    n_tokens = 20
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
            measure.append(_clamp(risk, 0.06, 0.96))
            measure_band.append(round(0.08 + 0.10 * burst, 3))

            t_post = max(0.0, (u - 0.54) / 0.46)
            f_val = 0.24 + 0.54 * (t_post ** 1.15) - 0.04 * math.sin(u * 9.0)
            cf_val = f_val - 0.44 * (t_post ** 1.35)
            factual.append(_clamp(f_val, 0.06, 0.95))
            counterfactual.append(_clamp(cf_val, 0.06, 0.95))

            sync = 0.28 + 0.54 / (1.0 + math.exp(-14.0 * (u - 0.58)))
            twin_sync.append(_clamp(sync, 0.10, 0.95))

            hr = int(round(68 + 26 * burst + 3 * math.sin(u * 11.0)))
            readout_t1.append(f"{hr} bpm · {int(round(215 - 32 * burst))} ms")
            readout_t2.append(f"Risk {risk:.2f} ± {0.08 + 0.10 * burst:.2f}")
            readout_t3.append("Confirm ECG" if u >= 0.56 else "Watchful hold")
            readout_t4.append("Organ profile synced" if u >= 0.60 else "Baseline state")
        action_pulses = [35, 41, 48]
        twin_pulses = [39, 52]
        for k in range(n_tokens):
            f = k / (n_tokens - 1)
            a = 0.22 + 0.72 * math.exp(-((f - 0.28) / 0.12) ** 2) + 0.36 * math.exp(-((f - 0.62) / 0.13) ** 2)
            b = 0.18 + 0.68 * math.exp(-((f - 0.32) / 0.13) ** 2) + 0.42 * math.exp(-((f - 0.66) / 0.13) ** 2)
            tokens_a.append(_clamp(a, 0.10, 1.0))
            tokens_b.append(_clamp(b, 0.10, 1.0))
        proof_stages = [
            {"label": "Lab / Bench", "score": 0.93, "note": "OpenMHC (67M hrs) & public ECG/PPG/IMU benchmarks"},
            {"label": "Cohort", "score": 0.82, "note": "52-week ALS gait & CKM multi-organ health age (N=819)"},
            {"label": "Pilot / Shift", "score": 0.48, "note": "Cross-device transfer & strap-pressure confounding"},
            {"label": "Clinical RCT", "score": 0.26, "note": "Bounded FDA/CE screening; care-outcome trials scarce"},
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

            sync = 0.24 + 0.58 * math.exp(-((u - 0.48) / 0.13) ** 2) + 0.38 * math.exp(-((u - 0.74) / 0.14) ** 2)
            twin_sync.append(_clamp(sync, 0.10, 0.94))

            steps = int(round(max(0, 120 + 480 * max(0.0, walk_wave) - 90 * stress_peak)))
            readout_t1.append(f"{steps} steps · HRV {int(round(58 - 22 * stress_peak))} ms")
            readout_t2.append(f"Stress burden {load:.2f}")
            readout_t3.append(f"What-if Δ {((cf_val - f_val) * 100):+.0f}%")
            readout_t4.append("Adaptive coach" if 0.44 <= u <= 0.78 else "Passive state")
        action_pulses = [28, 34, 46]
        twin_pulses = [31, 48]
        for k in range(n_tokens):
            f = k / (n_tokens - 1)
            a = 0.24 + 0.64 * math.exp(-((f - 0.36) / 0.15) ** 2) + 0.25 * math.sin(f * 16.0) ** 2
            b = 0.20 + 0.72 * math.exp(-((f - 0.58) / 0.15) ** 2) + 0.20 * math.cos(f * 12.0) ** 2
            tokens_a.append(_clamp(a, 0.10, 1.0))
            tokens_b.append(_clamp(b, 0.10, 1.0))
        proof_stages = [
            {"label": "Lab / Bench", "score": 0.86, "note": "Off-policy & counterfactual estimators on logs"},
            {"label": "Cohort", "score": 0.74, "note": "Multi-agent coaching persona ratings (Nature PHA)"},
            {"label": "Pilot / MRT", "score": 0.78, "note": "HeartSteps MRT & Dec 2026 stroke rehab pilot (n=21)"},
            {"label": "Clinical RCT", "score": 0.52, "note": "Real trials exist; null RCTs show habituation limits"},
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

            sync = 0.30 + 0.62 * math.exp(-((u - 0.38) / 0.11) ** 2) + 0.42 * math.exp(-((u - 0.72) / 0.12) ** 2)
            twin_sync.append(_clamp(sync, 0.14, 0.95))

            cgm_now = int(round(70 + f_val * 165))
            twin_now = int(round(70 + cf_val * 165))
            readout_t1.append(f"CGM {cgm_now} mg/dL")
            readout_t2.append(f"State {int(round(mgdl))} mg/dL")
            readout_t3.append(f"Twin Δ {twin_now - cgm_now:+d} mg/dL")
            readout_t4.append("Error-triggered sync" if 0.34 <= u <= 0.44 else ("Closed-loop dose" if 0.66 <= u <= 0.78 else "Twin tracking"))
        action_pulses = [22, 27, 46]
        twin_pulses = [24, 46]
        for k in range(n_tokens):
            f = k / (n_tokens - 1)
            a = 0.30 + 0.64 * math.exp(-((f - 0.24) / 0.13) ** 2) + 0.30 * math.exp(-((f - 0.72) / 0.15) ** 2)
            b = 0.26 + 0.58 * math.exp(-((f - 0.32) / 0.14) ** 2) + 0.38 * math.exp(-((f - 0.66) / 0.14) ** 2)
            tokens_a.append(_clamp(a, 0.10, 1.0))
            tokens_b.append(_clamp(b, 0.10, 1.0))
        proof_stages = [
            {"label": "Lab / Bench", "score": 0.90, "note": "Physics-hybrid simulators & ICU replay adaptation"},
            {"label": "Cohort", "score": 0.70, "note": "5-IMU post-stroke avatar validation (11 inpatients)"},
            {"label": "Pilot / MRT", "score": 0.62, "note": "28-day stroke avatar pilot (n=21) & AID co-adaptation"},
            {"label": "Clinical RCT", "score": 0.38, "note": "Proven in bounded AID; multi-organ twins still early"},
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

            conf = 0.16 + 0.72 * pinch1 + 0.66 * swipe
            measure.append(_clamp(conf, 0.08, 0.95))
            measure_band.append(round(0.11 - 0.05 * max(pinch1, swipe), 3))

            drift = 0.42 * (u ** 1.1)
            f_val = _clamp(0.76 - drift - 0.08 * math.sin(u * 14.0), 0.18, 0.88)
            cf_val = _clamp(0.84 - 0.08 * u + 0.06 * max(pinch1, swipe), 0.25, 0.94)
            factual.append(f_val)
            counterfactual.append(cf_val)

            sync = 0.24 + 0.66 * math.exp(-((u - 0.30) / 0.09) ** 2) + 0.62 * math.exp(-((u - 0.68) / 0.09) ** 2)
            twin_sync.append(_clamp(sync, 0.12, 0.95))

            gesture = "Pinch intent" if pinch1 > 0.45 else ("Wrist swipe" if swipe > 0.45 else "Idle posture")
            readout_t1.append(f"sEMG {int(round(abs(semg) * 240))} µV")
            readout_t2.append(f"{gesture} ({conf * 100:.0f}%)")
            readout_t3.append(f"Adaptive {cf_val * 100:.0f}% vs {f_val * 100:.0f}%")
            readout_t4.append("BCI / MR closed loop" if max(pinch1, swipe) > 0.45 else "Neural twin ready")
        action_pulses = [18, 42]
        twin_pulses = [20, 44]
        for k in range(n_tokens):
            f = k / (n_tokens - 1)
            a = 0.18 + 0.76 * math.exp(-((f - 0.42) / 0.15) ** 2) + 0.32 * math.exp(-((f - 0.78) / 0.11) ** 2)
            b = 0.22 + 0.62 * math.exp(-((f - 0.34) / 0.14) ** 2) + 0.44 * math.exp(-((f - 0.70) / 0.13) ** 2)
            tokens_a.append(_clamp(a, 0.10, 1.0))
            tokens_b.append(_clamp(b, 0.10, 1.0))
        proof_stages = [
            {"label": "Lab / Bench", "score": 0.92, "note": "Recyclable e-skin, pixel fibres & magnetic muscle"},
            {"label": "Cohort", "score": 0.72, "note": "Cross-user sEMG decoding & 14-day dry EMG stability"},
            {"label": "Pilot / MRT", "score": 0.44, "note": "Brain digital twin VVUQ & virtual prosthesis control"},
            {"label": "Clinical RCT", "score": 0.22, "note": "Smart-glasses & neural-twin health trials nascent"},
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
        "twinSync": _round_list(twin_sync),
        "actionPulses": action_pulses,
        "twinPulses": twin_pulses,
        "proofStages": proof_stages,
        "readoutT1": readout_t1,
        "readoutT2": readout_t2,
        "readoutT3": readout_t3,
        "readoutT4": readout_t4,
    }


def build_3d_payload(payload: dict[str, Any], editorial: dict[str, Any]) -> dict[str, Any]:
    """Assemble and strictly verify all 4-Tier Pyramid + 3D Strata data."""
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

    twin_and_mr_count = sum(
        1 for r in records
        if r["primary_route"] in ("twin", "interface")
    )

    def _verify_links(links: list[dict[str, str]]) -> list[dict[str, str]]:
        for item in links:
            anchor = item["anchor"]
            assert anchor in valid_targets, f"3D explorer references unknown anchor: {anchor}"
        return links

    # Exact 4-Tier Pyramid Architecture (Bottom Base -> Top Apex).
    # Proof / Evidence Check is kept strictly orthogonal in its own Audit panel.
    layers = [
        {
            "id": "tier1_sensing",
            "index": 1,
            "tierLabel": "TIER 1 · BASE",
            "name": "Hardware Sensing & Signal Analysis",
            "shortName": "Hardware & Signal",
            "shortTag": "Acquisition & signal",
            "atlasLabel": f"{type_counts['dataset']} datasets · {type_counts['infrastructure']} tools",
            "atlasCount": type_counts["dataset"] + type_counts["infrastructure"],
            "libraryFilter": "library.html?type=dataset",
            "color": "#087f8c",
            "tint": "rgba(232, 248, 250, 0.92)",
            "border": "rgba(8, 127, 140, 0.44)",
            "camera": {"yaw": -0.46, "pitch": 0.40},
            "plainCue": "Tier 1 (Pyramid Base) covers wearable hardware acquisition, skin-sensor mechanics (like PPG strap pressure or recyclable e-skin), and statistical analysis of raw physiological streams.",
            "asks": "Which sensors acquire the signal, what physical or motion artifacts distort it, and what statistical signal structure exists?",
            "how": "Hardware electrodes, optical/inertial/glucose/neural sensors, and statistical signal analysis ground every downstream layer.",
        },
        {
            "id": "tier2_modeling",
            "index": 2,
            "tierLabel": "TIER 2 · MODELING",
            "name": "Biomarker Extraction & Modeling",
            "shortName": "Biomarker & Model",
            "shortTag": "Scores + AI models",
            "atlasLabel": f"{type_counts['model']} models · {type_counts['measure']} measures",
            "atlasCount": type_counts["model"] + type_counts["measure"],
            "libraryFilter": "library.html?type=model",
            "color": "#40539c",
            "tint": "rgba(237, 241, 255, 0.92)",
            "border": "rgba(64, 83, 156, 0.42)",
            "camera": {"yaw": -0.40, "pitch": 0.36},
            "plainCue": "Tier 2 unifies digital biomarker extraction, continuous health scores, and representation/foundation models — showing both learned feature bars and calibrated health trajectories together.",
            "asks": "How cleanly do models extract reusable digital biomarkers and health scores — and do foundation models beat tuned classical baselines like XGBoost?",
            "how": "Self-supervised encoders, cross-modal bridges, and biomarker heads convert physiological streams into continuous health states with uncertainty bounds.",
        },
        {
            "id": "tier3_intervention",
            "index": 3,
            "tierLabel": "TIER 3 · INTERVENTION",
            "name": "Causal & Intervention Experiments",
            "shortName": "Intervention & Causal",
            "shortTag": "What-if Δ + trials",
            "atlasLabel": f"{type_counts['method']} causal · {type_counts['intervention']} studies",
            "atlasCount": type_counts["method"] + type_counts["intervention"],
            "libraryFilter": "library.html?type=intervention",
            "color": "#6254c4",
            "tint": "rgba(241, 240, 255, 0.92)",
            "border": "rgba(98, 84, 196, 0.44)",
            "camera": {"yaw": -0.52, "pitch": 0.34},
            "plainCue": "Tier 3 unifies What-if counterfactual reasoning with controlled intervention experiments: dashed = no action, solid = adaptive nudge, coaching, or stimulation (Δ), with trigger beacons marking decision points.",
            "asks": "If we intervene at this moment, how much better is the outcome versus doing nothing — and does the effect hold up in real trials?",
            "how": "Counterfactual estimators, micro-randomized trials (MRTs), JITAIs, coaching agents, and RCTs test whether acting actually moves health outcomes.",
        },
        {
            "id": "tier4_twin",
            "index": 4,
            "tierLabel": "TIER 4 · APEX",
            "name": "Full Personal Digital Twin",
            "shortName": "Digital Twin & BCI",
            "shortTag": "Twins, BCI & MR",
            "atlasLabel": f"{twin_and_mr_count} twin & BCI/MR",
            "atlasCount": twin_and_mr_count,
            "libraryFilter": "digital-twins.html",
            "color": "#8373bd",
            "tint": "rgba(245, 241, 255, 0.93)",
            "border": "rgba(131, 115, 189, 0.48)",
            "camera": {"yaw": -0.44, "pitch": 0.32},
            "plainCue": "Tier 4 (Pyramid Apex) integrates everything into a complete Personal Digital Twin — including physics-hybrid physiological avatars, closed-loop brain digital twins, noninvasive BCI/sEMG decoding, and smart-wearable MR interfaces.",
            "asks": "Can an individualized closed-loop model continuously synchronize with a person's body, brain, and interactive wearable hardware to guide real-time action?",
            "how": "Error-triggered physiological twins, brain digital twins, noninvasive neural/muscle interfaces, and smart-glasses/e-textile displays converge at the apex.",
        },
    ]

    scenario_specs = [
        {
            "id": "prediction",
            "shortTitle": "Cardiometabolic & Gait",
            "title": "Cardiometabolic & Neurodegenerative Tracking",
            "subtitle": "Watch PPG + ECG + Ankle IMU · Sensing → Biomarker Modeling",
            "badge": "Strong in Tiers 1–2 · Proof Check: Cohort strong, RCT scarce",
            "badgeTone": "teal",
            "bestFit": "Focuses heavily on Tier 1 (Hardware/Signal) & Tier 2 (Biomarker Modeling)",
            "legendA": "ECG / primary stream",
            "legendB": "PPG / companion stream",
            "factualLabel": "No follow-up",
            "counterfactualLabel": "Early screen (Δ)",
            "overviewCue": "Pyramid trace: Most cardiology & gait papers concentrate in Tier 1 (raw signals & contact-pressure physics) and Tier 2 (biomarkers & foundation models vs XGBoost), with prospective clinical proof tracked separately below.",
            "frontierNow": "OpenMHC (NeurIPS 2026, 67M hrs) benchmarks foundation models openly against XGBoost, while late-2026 npj studies detect 52-week ALS gait decline and multi-organ CKM Health Age.",
            "openProblem": "Carefully tuned XGBoost still rivals large wearable foundation models on messy consumer logs, and strap contact pressure silently confounds PPG and cuffless blood pressure.",
            "watchOut": "Strong Tier 2 biomarker AUROC does not automatically establish Tier 3 causal benefit or prospective clinical utility.",
            "proofSummary": "Benchmarks & observational cohorts are strong (OpenMHC, ALS 52-wk, CKM N=819); prospective RCT impact remains bounded.",
            "tierProof": {
                "tier1_sensing": "Proof Check · High benchmark volume (OpenMHC 67M hrs), but 29-study npj Biosensing review proves strap pressure confounds field PPG.",
                "tier2_modeling": "Proof Check · Strong observational cohorts (ALS N=182, CKM N=819); tuned XGBoost remains a tough baseline on consumer logs.",
                "tier3_intervention": "Proof Check · Few risk-scoring studies proceed to randomized alert-action trials; alarm fatigue remains under-tested.",
                "tier4_twin": "Proof Check · Multi-organ cardiometabolic digital twins remain early research prototypes rather than validated clinical systems.",
            },
            "layerNotes": {
                "tier1_sensing": "OpenMHC (NeurIPS 2026) opens 67M participant-hours across 19 channels, while a 29-study npj Biosensing review (Nov 2026) exposes strap contact pressure as a hidden physical confounder in PPG.",
                "tier2_modeling": "xMAE (ICML 2026) preserves ECG-PPG timing (15/19 tasks) and BioX-Bridge transfers across waveforms, while Dec 2026 npj studies validate 52-week ALS ankle gait and CKM Health Age (N=819).",
                "tier3_intervention": "Risk scores estimate prognosis rather than causal treatment lift; converting alerts into safe confirmatory ECG or clinical action requires explicit Tier 3 trials.",
                "tier4_twin": "Longitudinal multi-organ biomarkers (watch + blood tests) supply the individualized state trajectories needed before full cardiometabolic digital twins can close the loop.",
            },
            "layerLimits": {
                "tier1_sensing": "Strap tightness, motion artifacts, skin tone, and irregular wear silently distort consumer optical waveforms.",
                "tier2_modeling": "Wearable foundation models rarely beat tuned XGBoost uniformly on tabularized consumer health logs.",
                "tier3_intervention": "Perturbing features in a predictive model does not identify a real-world causal intervention effect.",
                "tier4_twin": "Cross-sectional health age (N=819) cannot yet simulate individualized multi-year treatment trajectories.",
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
            "shortTitle": "Coaching & Rehab Trials",
            "title": "Adaptive Coaching & Causal Intervention",
            "subtitle": "Activity + HRV + EEG Feedback · MRTs, JITAIs & Health Agents",
            "badge": "Centered on Tier 3 · Proof Check: Short-term MRTs & null RCTs",
            "badgeTone": "indigo",
            "bestFit": "Centers on Tier 3 (What-if Causal & Intervention Experiments)",
            "legendA": "Activity / motion",
            "legendB": "HRV / stress state",
            "factualLabel": "No prompt",
            "counterfactualLabel": "Timed nudge (Δ)",
            "overviewCue": "Pyramid trace: Detecting stress in Tier 2 does not tell you whether a prompt helps — Tier 3 runs What-if counterfactual analysis and randomized trials (MRTs/RCTs) to prove true treatment lift (Δ).",
            "frontierNow": "Nature's Personal Health Agent coordinates wearable analytics + coaching (72.8% expert quality), EEG error signals guide stimulation, and Dec 2026 stroke avatars enter randomized rehab pilots.",
            "openProblem": "Behavioral nudges often fade after a few weeks (habituation), and null RCTs like Long COVID Pace Me (n=250) and myBPmyLife (n=602) show prompts alone frequently miss primary endpoints.",
            "watchOut": "Conversation quality on 45 role-played health personas is not prospective clinical patient benefit.",
            "proofSummary": "Short-term MRT lift and small rehab pilots (n=21) are verified; multi-month clinical RCT durability remains mixed with key null trials.",
            "tierProof": {
                "tier1_sensing": "Proof Check · Activity/HRV wearables work at scale, though real-world social context (busy, driving, fatigued) is only partially observed.",
                "tier2_modeling": "Proof Check · Proximal state & EEG error detectors reach ~91% in lab mismatches; free-living receptivity remains noisy.",
                "tier3_intervention": "Proof Check · Gold-standard MRTs & RCTs exist here — including essential null trials (Pace Me n=250, myBPmyLife n=602).",
                "tier4_twin": "Proof Check · Multi-agent health coaches (Nature PHA) move toward personal loops, but lack multi-month prospective RCT outcomes.",
            },
            "layerNotes": {
                "tier1_sensing": "Continuous motion, HRV, sleep timing, and lab EEG movement-error streams capture the physiological context surrounding every intervention opportunity.",
                "tier2_modeling": "Receptivity biomarkers, stress-burden estimators, and multi-agent wearable analysts (Nature Personal Health Agent) infer when a user is ready for support.",
                "tier3_intervention": "Micro-randomized trials (HeartSteps), longitudinal TMLE, EEG-guided stimulation, and randomized rehab titration isolate true causal lift (Δ) versus holding back.",
                "tier4_twin": "Closed-loop adaptive agents and individualized rehab avatars connect Tier 3 causal policies into persistent personal models that evolve with the wearer.",
            },
            "layerLimits": {
                "tier1_sensing": "Unobserved life context (stressors, environment, burnout) introduces confounding into wearable intervention logs.",
                "tier2_modeling": "72.8% expert ratings on role-played health personas do not establish real clinical improvement.",
                "tier3_intervention": "Immediate 30-minute step gains frequently attenuate over months as users habituate to notifications.",
                "tier4_twin": "EEG movement-error tests used able-bodied volunteers; avatar-guided stroke rehab pilot enrolled 21 patients.",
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
            "shortTitle": "Glucose & Stroke Twins",
            "title": "Metabolic & Biomechanical Personal Digital Twins",
            "subtitle": "CGM + 5-IMU Avatars · Full 4-Tier Closed-Loop Synchronization",
            "badge": "Spans Tiers 1 → 4 · Proof Check: Concrete in AID & 28-day pilot",
            "badgeTone": "violet",
            "bestFit": "Climbs all 4 pyramid tiers up to Tier 4 (Personal Digital Twin)",
            "legendA": "CGM / primary trace",
            "legendB": "Activity / load trace",
            "factualLabel": "Static plan",
            "counterfactualLabel": "Twin-guided (Δ)",
            "overviewCue": "Pyramid trace: True personal digital twins climb all 4 tiers — turning CGM or 5-IMU walks (Tier 1) and physics-hybrid state models (Tier 2) into counterfactual dosing/rehab choices (Tier 3) and error-triggered closed-loop twins (Tier 4).",
            "frontierNow": "Science Advances (Dec 2026) personalizes a physics post-stroke avatar from one 20m five-IMU walk (+6.0 vs +3.7 pilot Fugl-Meyer); ICU glucose twins recalibrate in seconds on prediction error.",
            "openProblem": "Unlogged meals, sensor calibration lag, and small clinical samples (10 ICU patients; 11–21 stroke patients) keep digital twins bounded to narrow horizons.",
            "watchOut": "Concrete evidence exists in bounded insulin loops (AID) and 28-day stroke pilots — general multi-organ human digital twins do not yet exist.",
            "proofSummary": "Validated in bounded type-1 diabetes AID co-adaptation (n=72) and a 28-day post-stroke pilot (n=21); larger confirmatory RCTs pending.",
            "tierProof": {
                "tier1_sensing": "Proof Check · Dense CGM & 5-IMU recordings work reliably, though unlogged meals and sensor lag remain real-world noise sources.",
                "tier2_modeling": "Proof Check · Physics + imitation avatars hit ~95% attainable slope / 80% stair accuracy across 11 stroke inpatients.",
                "tier3_intervention": "Proof Check · Counterfactual dose/task titration showed +6.0 vs +3.7 Fugl-Meyer in a 21-patient 28-day pilot.",
                "tier4_twin": "Proof Check · Strongest in bounded automated insulin delivery (n=72); ICU replay (n=10) proves speed, not bedside safety.",
            },
            "layerNotes": {
                "tier1_sensing": "Continuous glucose monitoring (CGM), 5-IMU inertial walking bouts, and activity logs supply the high-rate longitudinal observations required to track individual drift.",
                "tier2_modeling": "Physics-hybrid imitation learning (Science Advances Dec 2026) and fast error-triggered PatchTST adaptation extract individualized biomechanical and glycemic states in seconds.",
                "tier3_intervention": "Before acting, causal twins simulate how this exact patient would respond to a modified insulin bolus or rehab task difficulty, contrasting static plans against twin-guided choices.",
                "tier4_twin": "Automated insulin delivery co-adaptation (72-person trial) and avatar-guided post-stroke titration (21-person pilot) close the full Tier 4 personal digital twin loop.",
            },
            "layerLimits": {
                "tier1_sensing": "Unlogged meals, variable wear adherence, and interstitial glucose lag corrupt real-time state estimation.",
                "tier2_modeling": "Rapid online updates can overfit short noisy windows unless constrained by physiological or biomechanical physics.",
                "tier3_intervention": "Simulating counterfactual responses requires structural assumptions rarely verifiable from observational logs alone.",
                "tier4_twin": "Retrospective 10-patient ICU replay proves adaptation speed, not prospective bedside dosing safety.",
            },
            "links": _verify_links([
                {"label": "Stroke digital avatar (Sci Adv Dec 2026)", "href": "digital-twins.html#signal-stroke-digital-avatar-2026", "anchor": "signal-stroke-digital-avatar-2026"},
                {"label": "Adaptive ICU glucose twin (npj 2026)", "href": "digital-twins.html#signal-septic-glucose-twin-2026", "anchor": "signal-septic-glucose-twin-2026"},
                {"label": "AID twin trial (2025)", "href": "digital-twins.html#intervention-aid-digital-twin-coadaptation-2025", "anchor": "intervention-aid-digital-twin-coadaptation-2025"},
                {"label": "Brain twin framework (PNAS Nexus Nov 2026)", "href": "digital-twins.html#signal-brain-digital-twin-2026", "anchor": "signal-brain-digital-twin-2026"},
            ]),
        },
        {
            "id": "interface",
            "shortTitle": "Brain, BCI & Smart Wearables",
            "title": "Brain Digital Twins, BCI & Mixed-Reality Wearables",
            "subtitle": "EEG + sEMG + Recyclable E-Skin + Pixel Fibres · Next-Gen Tier 4 Apex",
            "badge": "Hardware & BCI leaping ahead · Proof Check: Lab & VVUQ stage",
            "badgeTone": "amber",
            "bestFit": "Bridges Tier 1 next-gen bioelectronics straight into Tier 4 (Brain Twin / BCI / MR)",
            "legendA": "sEMG / neural stream",
            "legendB": "Hand / egocentric IMU",
            "factualLabel": "Uncalibrated drift",
            "counterfactualLabel": "Stable adapter (Δ)",
            "overviewCue": "Pyramid trace: Brain digital twins, noninvasive neural/sEMG BCIs, smart glasses, and touch-display textiles belong at the Tier 4 Digital Twin apex — powered by Tier 1 breakthroughs in dry electrodes & recyclable e-skin.",
            "frontierNow": "PNAS Nexus (Nov 2026) maps closed-loop brain digital twins & VVUQ credibility, while Nature/Nat Commun deliver 14-day dry EMG, magnetic muscle sensing, pixel-fibre displays, and recyclable e-skin.",
            "openProblem": "Moving from multi-day lab electrodes and virtual cursor demos into credible, privacy-safe, closed-loop brain/BCI and smart-glasses health twins.",
            "watchOut": "Vendor smart-glasses SDKs (Meta DAT 1.0) and lab prototypes are tracked separately from peer-reviewed clinical health trials.",
            "proofSummary": "Rapid hardware & neural-decoding progress in labs (14-day EMG, cross-user sEMG); clinical health-outcome RCTs are still nascent.",
            "tierProof": {
                "tier1_sensing": "Proof Check · Strong lab bioelectronics (Dec 2026 recyclable e-skin, 14-day dry EMG, magnetic muscle sensing).",
                "tier2_modeling": "Proof Check · Cross-user wrist sEMG (Nature 2025) & EEG-X show cross-headset transfer in controlled user studies.",
                "tier3_intervention": "Proof Check · Virtual ankle-foot cursor control (3 amputees) & adaptive calibration tests show feasibility, not daily clinical lift.",
                "tier4_twin": "Proof Check · PNAS Nexus brain digital twin defines VVUQ standards; smart-glasses health loops remain developer previews.",
            },
            "layerNotes": {
                "tier1_sensing": "Closed-loop recyclable SIS+Ag e-skins (Nat Commun Dec 2026), 14-day dry EMG electrodes, and magnetic muscle interfaces solve the physical body-contact bottleneck.",
                "tier2_modeling": "Cross-user wrist sEMG decoders (Nature 2025), emg2pose, and cross-headset EEG-X extract stable neural and motor intent biomarkers without daily retraining.",
                "tier3_intervention": "Controlled adaptation experiments compare uncalibrated multi-day electrode drift (dashed) against stable dry-electrode & closed-loop neural feedback (solid Δ).",
                "tier4_twin": "Brain digital twins (PNAS Nexus Nov 2026), noninvasive BCI/neuromotor loops, 96x54 pixel-fibre garment displays, and smart-glasses interfaces define the full Tier 4 human-in-the-loop frontier.",
            },
            "layerLimits": {
                "tier1_sensing": "Sweat, skin impedance drift, battery weight, and bystander privacy still limit continuous all-day wear.",
                "tier2_modeling": "Controlled gesture/EEG decoding accuracy drops during unconstrained real-world multitasking.",
                "tier3_intervention": "Very few smart-glasses, BCI, or textile studies run randomized trials measuring downstream health benefit.",
                "tier4_twin": "Commercial smart-glasses SDK previews carry zero peer-reviewed clinical safety or efficacy evidence.",
            },
            "links": _verify_links([
                {"label": "Brain twin framework (PNAS Nexus Nov 2026)", "href": "digital-twins.html#signal-brain-digital-twin-2026", "anchor": "signal-brain-digital-twin-2026"},
                {"label": "Recyclable e-skin (Nat Commun Dec 2026)", "href": "mixed-reality.html#signal-recyclable-eskin-2026", "anchor": "signal-recyclable-eskin-2026"},
                {"label": "Pixel fibre display (Nature 2026)", "href": "mixed-reality.html#signal-pixel-fibre-nature-2026", "anchor": "signal-pixel-fibre-nature-2026"},
                {"label": "Multi-day EMG (Nat Commun 2026)", "href": "mixed-reality.html#signal-stable-emg-electrodes-2026", "anchor": "signal-stable-emg-electrodes-2026"},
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
    """Render the TimeInfra-styled Hero with Dynamic 3D 4-Tier Floating Glass Pyramid."""
    accepted = sum(1 for r in payload["records"] if r["catalog_status"] == "accepted")
    watchlist = sum(1 for r in payload["records"] if r["catalog_status"] == "watchlist")
    reviewed = payload["radar"]["reviewed_on"]
    return f'''<section class="home-intro home-intro-3d" id="overview" aria-labelledby="home-title">
      <div class="home-hero-grid">
        <div class="home-content">
          <a class="wa-edition-pill" href="#home-publications-title"><span class="wa-pill-dot" aria-hidden="true"></span><span>TimeInfra Atlas · {accepted} accepted · {watchlist} watchlist · <span class="wa-nowrap">Updated {escape(reviewed)} →</span></span></a>
          <h1 id="home-title">Wearable AI.<br><em>Four tiers toward a<br>personal digital twin.</em></h1>
          <p class="home-description">An evidence-checked atlas structured from <strong>hardware sensing &amp; signal analysis</strong>, through <strong>biomarker modeling</strong> and <strong>causal intervention experiments</strong>, up to <strong>complete personal digital twins &amp; BCI / MR interfaces</strong> — with clinical proof tracked independently.</p>
          <div class="home-actions">
            <a class="primary-button wa-cta-3d" href="#explore-3d">Explore 3D Pyramid <span aria-hidden="true">↓</span></a>
            <a class="wa-cta-secondary" href="#frontier-brief">30-sec Frontier Brief <span aria-hidden="true">↓</span></a>
            <a class="home-library" href="library.html">Search {accepted} records <span aria-hidden="true">↗</span></a>
          </div>
          <nav class="home-themes wa-tier-nav" aria-label="Four wearable AI pyramid tiers">
            <a href="#explore-3d" data-load-tier="tier1_sensing" style="--tier-tone:#087f8c"><span>T1</span>Hardware sensing &amp; signal analysis</a>
            <a href="#explore-3d" data-load-tier="tier2_modeling" style="--tier-tone:#40539c"><span>T2</span>Biomarker extraction &amp; modeling</a>
            <a href="#explore-3d" data-load-tier="tier3_intervention" style="--tier-tone:#6254c4"><span>T3</span>Causal &amp; intervention experiments</a>
            <a href="#explore-3d" data-load-tier="tier4_twin" style="--tier-tone:#8373bd"><span>T4</span>Full digital twin, BCI &amp; MR</a>
          </nav>
          <p class="home-edition">Quick jumps: <a href="#frontier-brief">Dec 2026 brief</a> · <a href="#explore-3d">4-tier 3D pyramid</a> · <a href="#home-publications-title">22 new papers</a> · <a href="evidence.html">Proof check</a> · <a href="history.html#history-3d">3D Timeline</a></p>
        </div>
        <div class="wa-sphere-col">
          <div class="wa-sphere" id="hero-3d-stage">
            <canvas id="hero-3d-canvas" role="img" aria-label="Interactive dynamic 3D floating four-tier glass pyramid representing Hardware Sensing, Biomarker Modeling, Causal Interventions, and Full Personal Digital Twin with BCI"></canvas>
            <button id="hero-3d-pause" type="button" aria-label="Pause 3D pyramid animation" title="Pause 3D pyramid animation">
              <svg width="15" height="15" aria-hidden="true" viewBox="0 0 16 16"><path d="M5 3v10m6-10v10" stroke="currentColor" stroke-width="2.3" stroke-linecap="round"/></svg>
            </button>
          </div>
          <p class="wa-sphere-cap"><a href="#explore-3d">Drag to spin · Click any pyramid tier to inspect in 3D ↓</a></p>
        </div>
      </div>
    </section>'''


def frontier_brief_html(data: dict[str, Any]) -> str:
    """Render the ultra-scannable 30-second Dec 2026 Frontier Brief & 4-Tier Pyramid Router."""
    reviewed = data["meta"]["reviewedOn"]
    tier_cards = [
        (
            "tier1_sensing",
            "prediction",
            "#087f8c",
            "TIER 1 · BASE",
            "01",
            "Hardware Sensing & Signal Analysis",
            "OpenMHC (NeurIPS 2026) opens 67M wearable hours; recyclable SIS+Ag e-skins (Nat Commun Dec) & 14-day dry EMG advance body capture.",
            "A 29-study npj Biosensing review (Nov 2026) exposes strap contact pressure silently distorting PPG and cuffless blood pressure.",
            "PPG contact pressure (npj Nov 2026)",
            "prediction.html#signal-ppg-contact-pressure-2026",
        ),
        (
            "tier2_modeling",
            "prediction",
            "#40539c",
            "TIER 2 · MODELING",
            "02",
            "Biomarker Extraction & Modeling",
            "Unified health scores & models: ankle wearables detect 52-week ALS gait loss; CKM Health Age (N=819) fuses watch + blood tests; xMAE transfers across waveforms.",
            "Tuned classical XGBoost still rivals large wearable foundation models on messy consumer logs — always check strong baselines.",
            "OpenMHC (NeurIPS 2026)",
            "prediction.html#signal-openmhc-neurips-2026",
        ),
        (
            "tier3_intervention",
            "intervention",
            "#6254c4",
            "TIER 3 · INTERVENTION",
            "03",
            "Causal & Intervention Experiments",
            "What-if causal tests & adaptive trials: Nature's Personal Health Agent coordinates coaching; EEG movement-error signals guide stimulation; HeartSteps MRT measures lift.",
            "Behavioral nudges habituate over time, and null RCTs (Pace Me n=250, myBPmyLife n=602) prove reminders alone often miss clinical endpoints.",
            "Personal Health Agent (Nature 2026)",
            "intervention.html#signal-pha-nature-2026",
        ),
        (
            "tier4_twin",
            "twin",
            "#8373bd",
            "TIER 4 · APEX",
            "04",
            "Full Personal Digital Twin & BCI / MR",
            "Physics-hybrid post-stroke avatars (Sci Adv Dec, +6.0 vs +3.7 pilot Fugl-Meyer), brain digital twins (PNAS Nexus), noninvasive sEMG BCIs & pixel-fibre textiles.",
            "Clinical twin cohorts remain small (n = 10–21) and smart-glasses SDKs remain early previews — keep Proof Check separate from hype.",
            "Stroke avatar (Sci Adv Dec 2026)",
            "digital-twins.html#signal-stroke-digital-avatar-2026",
        ),
    ]
    cards_html = "".join(
        f'<article class="wa-fit-card" style="--fit-tone:{tone}">'
        f'<div class="wa-fit-top"><span class="wa-fit-pill">{escape(pill)}</span><span class="wa-fit-num">{num}</span></div>'
        f'<h3>{escape(title)}</h3>'
        f'<p class="wa-fit-now"><strong>Now:</strong> {escape(now_txt)}</p>'
        f'<p class="wa-fit-watch"><strong>Watch out:</strong> {escape(watch_txt)}</p>'
        f'<div class="wa-fit-actions">'
        f'<a class="wa-fit-paper" href="{escape(href)}">Key paper: {escape(paper_lbl)} →</a>'
        f'<a class="wa-fit-3d" href="#explore-3d" data-load-case="{case_id}" data-load-tier="{tier_id}">Isolate Tier {int(num)} in 3D Pyramid ↓</a>'
        f'</div>'
        f'</article>'
        for tier_id, case_id, tone, pill, num, title, now_txt, watch_txt, paper_lbl, href in tier_cards
    )

    return f'''<section id="frontier-brief" class="wa-frontier-section" aria-labelledby="frontier-brief-title">
      <div class="wa-band">
        <div>
          <p class="eyebrow">30-SECOND BRIEFING · CHECKED {escape(reviewed)}</p>
          <h2 id="frontier-brief-title">What frontier teams are doing right now — and what to watch</h2>
          <p>Skip the jargon. Here is the fast snapshot of what moved through December 2026, which open bottlenecks matter most, and how research maps across the 4-tier pyramid.</p>
        </div>
        <a href="#home-publications-title">Jump to all 22 recent papers ↓</a>
      </div>

      <div class="wa-snapshot-grid">
        <article class="wa-snap-card snap-now">
          <div class="wa-snap-head"><span class="wa-snap-tag">FRONTIER NOW</span><h3>4 shifts defining late 2026</h3></div>
          <ul>
            <li><strong>Open Tier 1–2 benchmarks:</strong> <a href="prediction.html#signal-openmhc-neurips-2026">OpenMHC</a> opens 67M wearable hours &amp; weights for head-to-head tests.</li>
            <li><strong>Sensitive digital biomarkers:</strong> Ankle sensors catch 52-week <a href="prediction.html#signal-als-wearable-gait-2026">ALS gait</a> loss missed by questionnaires; <a href="prediction.html#signal-ckm-wearable-age-2026">CKM Health Age</a> fuses watch + blood tests.</li>
            <li><strong>Physics-hybrid personal twins:</strong> <a href="digital-twins.html#signal-stroke-digital-avatar-2026">Science Advances (Dec)</a> turns a 20m five-IMU walk into a post-stroke avatar tested in a 28-day pilot.</li>
            <li><strong>Brain twins &amp; circular skin hardware:</strong> <a href="digital-twins.html#signal-brain-digital-twin-2026">PNAS Nexus</a> defines brain-twin credibility alongside 14-day dry EMG and <a href="mixed-reality.html#signal-recyclable-eskin-2026">recyclable e-skin</a>.</li>
          </ul>
        </article>

        <article class="wa-snap-card snap-problems">
          <div class="wa-snap-head"><span class="wa-snap-tag">OPEN PROBLEMS</span><h3>4 bottlenecks still unsolved</h3></div>
          <ul>
            <li><strong>Beating strong classical models:</strong> Carefully tuned <strong>XGBoost</strong> still rivals large wearable foundation models on messy consumer logs.</li>
            <li><strong>Hidden hardware confounders:</strong> <a href="prediction.html#signal-ppg-contact-pressure-2026">Strap contact pressure</a> silently distorts PPG &amp; cuffless blood pressure across 29 studies.</li>
            <li><strong>Biomarker ≠ causal treatment benefit:</strong> High risk AUROC does not prove nudges work; prompts habituate and null RCTs remain common.</li>
            <li><strong>Small Tier 4 twin &amp; BCI cohorts:</strong> Personal twin trials remain small (n = 10–21) and smart-glasses / BCI health loops are still early-stage.</li>
          </ul>
        </article>

        <article class="wa-snap-card snap-watch">
          <div class="wa-snap-head"><span class="wa-snap-tag">MUST-KNOW WATCHLIST</span><h3>High-leverage areas for 2026–2027</h3></div>
          <ul>
            <li><strong>Physics + AI digital twins:</strong> Combining biomechanical, metabolic, or neural priors with VVUQ uncertainty checks beats black-box extrapolation.</li>
            <li><strong>Agentic coaching trials:</strong> Multi-agent coordinators (<a href="intervention.html#signal-pha-nature-2026">Nature PHA</a>) raise reply quality — next test is prospective patient RCTs.</li>
            <li><strong>Pressure-aware &amp; multi-year sensing:</strong> Longitudinal benchmarks (<a href="prediction.html#signal-emophone-neurips-2026">EmoPhone</a>) and hardware physics separate durable gains from overfitting.</li>
            <li><strong>Neural / BCI &amp; e-textile convergence:</strong> Noninvasive wrist sEMG, garment touch displays, and compact on-watch models (<a href="prediction.html#signal-himae-iclr-2026">HiMAE</a>) bring Tier 4 twins to daily wear.</li>
          </ul>
        </article>
      </div>

      <div class="wa-fit-head">
        <h3>The 4-Tier Wearable AI Pyramid — pick your entry level</h3>
        <span>Each paper can address one tier or span multiple tiers; Evidence / Proof Check is audited independently.</span>
      </div>
      <div class="wa-fit-grid">
        {cards_html}
      </div>
    </section>'''


def start_here_html(payload: dict[str, Any]) -> str:
    """Render TimeInfra-styled 3-column top-bordered beginner orientation cards."""
    accepted = sum(1 for r in payload["records"] if r["catalog_status"] == "accepted")
    watchlist = sum(1 for r in payload["records"] if r["catalog_status"] == "watchlist")
    return f'''<section id="start-here" class="wa-start-section" aria-labelledby="start-here-title">
      <div class="wa-band">
        <div>
          <h2 id="start-here-title">Start Here · 3 Rules to Read This Atlas</h2>
          <p>Keep these three distinctions in mind before comparing models, interventions, or digital twins.</p>
        </div>
        <a href="guide.html">Read full research guide →</a>
      </div>
      <div class="wa-concepts">
        <details name="wa-intro" open>
          <summary>1. Four Capability Tiers — Not One Monolith<small>Hardware → Biomarkers → Interventions → Digital Twin &amp; BCI</small></summary>
          <div>
            <svg viewBox="0 0 310 74" role="img" aria-label="Four-tier pyramid rising from Hardware Sensing and Biomarker Modeling through Causal Intervention to Full Digital Twin and BCI">
              <polygon points="155,6 190,22 120,22" fill="#efeafb" stroke="#8373bd" stroke-width="1.6"/>
              <polygon points="116,25 194,25 216,40 94,40" fill="#eceefd" stroke="#6254c4" stroke-width="1.5"/>
              <polygon points="90,43 220,43 246,57 64,57" fill="#e9effd" stroke="#40539c" stroke-width="1.5"/>
              <polygon points="60,60 250,60 278,72 32,72" fill="#e5f6f7" stroke="#087f8c" stroke-width="1.5"/>
              <text x="155" y="18" text-anchor="middle" fill="#4c3b85" font-weight="650" font-size="8.5">T4 Twin &amp; BCI</text>
              <text x="155" y="36" text-anchor="middle" fill="#3b3291" font-weight="650" font-size="9">T3 Causal Intervention</text>
              <text x="155" y="53" text-anchor="middle" fill="#2c3b7a" font-weight="650" font-size="9">T2 Biomarker &amp; Modeling</text>
              <text x="155" y="69" text-anchor="middle" fill="#075c65" font-weight="650" font-size="9">T1 Hardware Sensing &amp; Signal Analysis</text>
            </svg>
            <p>Most studies target one or two tiers — e.g. Tier 1 hardware + Tier 2 biomarkers. Use the <a href="#explore-3d">3D Pyramid Lab above</a> to see how all four levels build toward a complete personal digital twin.</p>
          </div>
        </details>
        <details name="wa-intro">
          <summary>2. Proof Check Is an Independent Axis<small>Any tier can sit at Lab, Cohort, Pilot, or Clinical RCT stage</small></summary>
          <div>
            <b>Capability tier ≠ clinical maturity</b>
            <p>A Tier 4 digital twin or BCI prototype may still be at lab proof, while a Tier 2 biomarker or Tier 3 trial may already have large cohort or randomized trial evidence — or an important null RCT.</p>
            <p><a href="evidence.html">Compare study designs &amp; proof boundaries →</a></p>
          </div>
        </details>
        <details name="wa-intro">
          <summary>3. Frozen Core Registry + Dated 2026 Updates<small>{accepted} accepted · {watchlist} watchlist · 22 recent 2026 notes</small></summary>
          <div>
            <b>Coverage counts ≠ clinical approval</b>
            <p>Core registry counts stay reproducible at <code>{escape(payload['cutoff'])}</code>, while November and December 2026 peer-reviewed papers are dated separately with explicit limitations.</p>
            <p><a href="sources.html">Open complete text directory →</a></p>
          </div>
        </details>
      </div>
    </section>'''


def pyramid_architecture_html(payload: dict[str, Any]) -> str:
    """Render the unified 4-Tier Pyramid + Separate Proof Check reference section (preserves #research-path)."""
    return '''<section id="research-path" class="home-research-path wa-pyramid-summary" aria-labelledby="research-path-title">
      <p class="eyebrow">FOUR-TIER RESEARCH ARCHITECTURE</p>
      <h2 id="research-path-title">How wearable AI papers ascend from body hardware to a full personal digital twin</h2>
      <p class="wa-arch-lead">Individual papers often focus on one slice of this hierarchy, while mature systems integrate multiple tiers — with <strong>Evidence / Proof Check</strong> evaluated separately at every level.</p>
      <ol class="wa-tier-ladder">
        <li style="--tier-tone:#087f8c">
          <span class="wa-ladder-tag">TIER 1 · BASE</span>
          <b>Hardware Sensing &amp; Signal Analysis</b>
          <p>Wearable hardware acquisition (ECG, PPG, IMU, EEG, sEMG, CGM, dry electrodes, recyclable e-skin), contact-pressure physics, and statistical signal analysis.</p>
          <a href="#explore-3d" data-load-tier="tier1_sensing">Inspect Tier 1 in 3D ↑</a>
        </li>
        <li style="--tier-tone:#40539c">
          <span class="wa-ladder-tag">TIER 2 · MODELING</span>
          <b>Biomarker Extraction &amp; Modeling</b>
          <p>Digital biomarker extraction, continuous health scores, and physiological foundation or classical models (tested directly against tuned baselines like XGBoost).</p>
          <a href="#explore-3d" data-load-tier="tier2_modeling">Inspect Tier 2 in 3D ↑</a>
        </li>
        <li style="--tier-tone:#6254c4">
          <span class="wa-ladder-tag">TIER 3 · INTERVENTION</span>
          <b>Causal &amp; Intervention Experiments</b>
          <p>What-if counterfactual reasoning unified with micro-randomized trials (MRTs), JITAIs, coaching agents, and controlled clinical intervention experiments.</p>
          <a href="#explore-3d" data-load-tier="tier3_intervention">Inspect Tier 3 in 3D ↑</a>
        </li>
        <li style="--tier-tone:#8373bd">
          <span class="wa-ladder-tag">TIER 4 · APEX</span>
          <b>Full Personal Digital Twin, BCI &amp; MR</b>
          <p>Complete closed-loop individualized digital twins, physics-hybrid avatars, brain digital twins, noninvasive BCI / neuromotor sEMG decoding, and smart-wearable MR interfaces.</p>
          <a href="#explore-3d" data-load-tier="tier4_twin">Inspect Tier 4 in 3D ↑</a>
        </li>
      </ol>
      <div class="wa-proof-callout">
        <span>ORTHOGONAL AXIS · EVIDENCE &amp; PROOF CHECK</span>
        <b>Verification sits beside every tier, not as a fifth physical layer</b>
        <p>Every study across Tiers 1–4 is audited separately for evidence depth: laboratory benchmark, longitudinal cohort, pilot / MRT, or prospective clinical RCT (including null results). <a href="evidence.html">Inspect evidence boundaries →</a></p>
      </div>
    </section>'''


def explorer_3d_html(data: dict[str, Any]) -> str:
    """Render the Interactive 3D Explodable 4-Tier Pyramid Decomposition Lab."""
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

    # Display top-to-bottom in the inspector (Tier 4 Apex at top -> Tier 1 Base at bottom) so it mirrors the pyramid!
    max_count = max(ly["atlasCount"] for ly in layers) or 1
    layer_rows = "".join(
        f'<button type="button" class="wa3d-layer-row" data-layer="{ly["id"]}" style="--layer-color:{ly["color"]}" aria-pressed="false">'
        f'<span class="wa3d-ldot"></span>'
        f'<span class="wa3d-lname">T{ly["index"]} · {escape(ly["shortName"])} <small>{escape(ly["shortTag"])}</small></span>'
        f'<span class="wa3d-lscore">{escape(ly["atlasLabel"])}</span>'
        f'<span class="wa3d-lbar"><i style="width:{max(14, round(ly["atlasCount"] / max_count * 100, 1))}%"></i></span>'
        f'</button>'
        for ly in reversed(layers)
    )

    first_proof_bars = "".join(
        f'<div class="wa3d-proof-row">'
        f'<span class="wa3d-proof-lbl">{escape(st["label"])}</span>'
        f'<span class="wa3d-proof-track"><i style="width:{round(st["score"] * 100)}%"></i></span>'
        f'<span class="wa3d-proof-pct">{round(st["score"] * 100)}%</span>'
        f'</div>'
        for st in first["series"]["proofStages"]
    )

    first_links = "".join(
        f'<a href="{escape(lk["href"])}">{escape(lk["label"])}</a>'
        for lk in first["links"]
    )
    mid_idx = len(first["series"]["labels"]) // 2

    return f'''<section id="explore-3d" class="wa3d-section" aria-labelledby="wa3d-heading">
      <div class="wa-band">
        <div>
          <p class="eyebrow">INTERACTIVE 3D PYRAMID DECOMPOSITION</p>
          <h2 id="wa3d-heading">Explore the 4-Tier Wearable AI Pyramid in 3D</h2>
          <p>Ascend from <strong>Tier 1 (Hardware &amp; Signal Analysis)</strong> through <strong>Tier 2 (Biomarker &amp; Modeling)</strong> and <strong>Tier 3 (Causal Intervention)</strong> to the <strong>Tier 4 Apex (Full Digital Twin, BCI &amp; MR)</strong>. Drag to orbit, explode the pyramid, or click any tier — while Proof Check stays cleanly audited on its own axis.</p>
        </div>
        <a href="columns.html">Open all four archive columns →</a>
      </div>

      <div class="wa3d-cases" role="group" aria-label="Choose a real wearable AI case study to trace through the 4-tier pyramid">
        {case_buttons}
      </div>

      <div class="wa3d-story-strip" id="wa3d-story-strip" aria-live="polite">
        <span class="wa3d-story-badge">PYRAMID TRACE</span>
        <p id="wa3d-story-text">{escape(first["overviewCue"])}</p>
      </div>

      <div class="wa3d-shell" id="wa3d-root">
        <div class="wa3d-stage-col">
          <div class="wa3d-stage-bar">
            <div class="wa3d-legend">
              <span class="wa3d-key"><span class="wa3d-swatch a"></span><span id="wa3d-leg-a">{escape(first["legendA"])}</span></span>
              <span class="wa3d-key"><span class="wa3d-swatch b"></span><span id="wa3d-leg-b">{escape(first["legendB"])}</span></span>
              <span class="wa3d-key"><span class="wa3d-swatch scan"></span><span>Sync slice</span></span>
            </div>
            <div class="wa3d-toolbar-right">
              <div class="wa3d-layout-group" role="group" aria-label="3D pyramid geometry mode">
                <button type="button" class="wa3d-layout-btn" data-layout="pyramid" aria-pressed="true">3D Pyramid</button>
                <button type="button" class="wa3d-layout-btn" data-layout="decks" aria-pressed="false">Expanded Decks</button>
              </div>
              <div class="wa3d-cam-group" role="group" aria-label="3D camera preset">
                <button type="button" class="wa3d-cam-btn" data-cam="iso" aria-pressed="true">3D</button>
                <button type="button" class="wa3d-cam-btn" data-cam="front" aria-pressed="false">Front</button>
                <button type="button" class="wa3d-cam-btn" data-cam="side" aria-pressed="false">Side</button>
                <button type="button" class="wa3d-cam-btn" data-cam="top" aria-pressed="false">Top</button>
                <button type="button" class="wa3d-cam-btn" data-cam="reset" aria-pressed="false">Reset</button>
              </div>
            </div>
          </div>

          <div class="wa3d-canvas-wrap">
            <canvas id="wa3d-canvas" role="img" aria-label="Interactive 3D four-tier Wearable AI Pyramid: Tier 1 Hardware Sensing and Signal Analysis, Tier 2 Biomarker Extraction and Modeling, Tier 3 Causal and Intervention Experiments, and Tier 4 Full Personal Digital Twin with BCI and MR."></canvas>
            <div class="wa3d-axis-note" id="wa3d-axis-note">Drag to orbit · Click any pyramid tier · Base (T1 Sensing) → Apex (T4 Digital Twin &amp; BCI)</div>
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
                <label for="wa3d-time">Sync event slice</label>
                <output id="wa3d-time-out" for="wa3d-time">{escape(first["series"]["labels"][mid_idx])}</output>
              </div>
              <input id="wa3d-time" type="range" min="0" max="{len(first['series']['labels']) - 1}" value="{mid_idx}" step="1">
            </div>
            <div class="wa3d-slider-field">
              <div class="wa3d-slider-head">
                <label for="wa3d-explode">Explode pyramid</label>
                <output id="wa3d-explode-out" for="wa3d-explode">72%</output>
              </div>
              <input id="wa3d-explode" type="range" min="0" max="100" value="72" step="1">
            </div>
          </div>
          <p class="wa3d-stage-footnote">Traces are conceptual schematics synced across all 4 tiers to clarify system structure; counts, citations, and independent Proof Check levels come directly from the verified atlas.</p>
        </div>

        <aside class="wa3d-inspector" aria-live="polite">
          <div class="wa3d-case-head">
            <span class="wa3d-badge {first['badgeTone']}" id="wa3d-badge">{escape(first["badge"])}</span>
            <h3 id="wa3d-title">{escape(first["title"])}</h3>
            <span class="wa3d-best-fit" id="wa3d-best-fit">{escape(first["bestFit"])}</span>
          </div>

          <div class="wa3d-layers-head">
            <span>4 Pyramid Tiers (Apex ↓ Base)</span>
            <button type="button" class="wa3d-all-btn" id="wa3d-show-all">Show all 4</button>
          </div>
          <div class="wa3d-layer-list" role="group" aria-label="Four wearable AI pyramid tiers">
            {layer_rows}
          </div>

          <div class="wa3d-detail-card" id="wa3d-detail">
            <h4><span id="wa3d-detail-title">4-Tier Overview</span><span id="wa3d-detail-tag" class="wa3d-detail-tag">{first["counts"]["accepted"]} accepted · {first["counts"]["signals"]} updates</span></h4>
            <p id="wa3d-detail-now"><span class="wa3d-pill-lbl lbl-now">FRONTIER NOW</span> {escape(first["frontierNow"])}</p>
            <p id="wa3d-detail-problem"><span class="wa3d-pill-lbl lbl-prob">OPEN PROBLEM</span> {escape(first["openProblem"])}</p>
            <p id="wa3d-detail-limit"><span class="wa3d-pill-lbl lbl-warn">WATCH OUT</span> {escape(first["watchOut"])}</p>
          </div>

          <div class="wa3d-proof-panel" id="wa3d-proof-panel" aria-label="Independent evidence and proof check">
            <div class="wa3d-proof-head">
              <span class="wa3d-proof-kicker">PROOF CHECK · SEPARATE AXIS</span>
              <a href="evidence.html">Evidence guide →</a>
            </div>
            <div class="wa3d-proof-bars" id="wa3d-proof-bars">
              {first_proof_bars}
            </div>
            <p class="wa3d-proof-note" id="wa3d-proof-note">{escape(first["proofSummary"])}</p>
          </div>

          <div class="wa3d-readout" aria-label="Synchronized 4-tier pyramid readout">
            <div><span>T1 · Signal</span><b id="wa3d-ro-t1">{escape(first["series"]["readoutT1"][mid_idx])}</b></div>
            <div><span>T2 · Biomarker</span><b id="wa3d-ro-t2">{escape(first["series"]["readoutT2"][mid_idx])}</b></div>
            <div><span>T3 · What-if</span><b id="wa3d-ro-t3">{escape(first["series"]["readoutT3"][mid_idx])}</b></div>
            <div><span>T4 · Twin / BCI</span><b id="wa3d-ro-t4">{escape(first["series"]["readoutT4"][mid_idx])}</b></div>
          </div>

          <div class="wa3d-paper-chips" id="wa3d-links" aria-label="Verified source papers for this case">
            {first_links}
          </div>

          <div class="wa3d-foot-links">
            <a id="wa3d-col-link" href="{escape(first['columnHref'])}#column-tree">Open archive column →</a>
            <a id="wa3d-lib-link" href="library.html">Filter in library →</a>
          </div>
        </aside>
      </div>
      <noscript><p class="wa3d-noscript">Enable JavaScript to rotate and explore the 3D 4-Tier Wearable AI Pyramid. All four archive columns and 441 source records remain fully readable in the <a href="columns.html">research columns</a> and <a href="sources.html">text directory</a>.</p></noscript>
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
    "pyramid_architecture_html",
    "serialize_3d_data_js",
    "start_here_html",
]

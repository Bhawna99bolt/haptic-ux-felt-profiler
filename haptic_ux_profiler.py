# Copyright (c) 2026 Bhawna Ahirwar | MIT License
"""Zero-dependency felt-haptic experience (HX) profiling engine.

Ratings use a 0..100 scale. The default HX index is the unweighted mean of
five dimension scores; callers may supply non-negative dimension weights.
Novelty correction is deliberately transparent and configurable: the
novelty excess above a neutral baseline decays exponentially with cumulative
exposure. Body-region normalization uses documented relative sensitivity
factors and is not a substitute for device-specific psychophysics.
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

DIMENSIONS = {
    "affect_emotion": ("enjoyment", "valence", "arousal", "comfort"),
    "perception_embodiment": ("realism", "harmony", "agency", "device_unawareness"),
    "cognitive": ("immersion", "expressiveness", "task_load"),
    "motivational": ("engagement", "call_to_action"),
    "technical_quality": ("consistency", "clarity", "wearability"),
}
BODY_REGION_SENSITIVITY = {
    "Hand/Fingertip": 1.00,
    "Forearm": 0.78,
    "Torso/Vest": 0.62,
    "Head/VR": 0.88,
    "Foot/Sole": 0.72,
    "Mid-Air": 0.55,
}
MODALITIES = ("lra", "erm", "piezo", "mid_air", "other")
DEFAULT_WEIGHTS = {name: 1.0 for name in DIMENSIONS}


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s must be numeric" % field)
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("%s must be finite" % field)
    return result


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def normalize_rating(value: Any, field: str = "rating") -> float:
    """Validate and clamp a rating to the supported 0..100 scale."""
    return clamp(_number(value, field))


def score_dimensions(ratings: Mapping[str, Mapping[str, Any]]) -> Dict[str, Any]:
    """Score each HX dimension as the mean of its declared indicators.

    Missing indicators are ignored, but every dimension must have at least
    one supplied indicator. Indicator scores are normalized to 0..100.
    """
    result: Dict[str, Any] = {}
    for dimension, indicators in DIMENSIONS.items():
        supplied = ratings.get(dimension, {})
        if not isinstance(supplied, Mapping):
            raise ValueError("%s ratings must be an object" % dimension)
        values = [normalize_rating(supplied[key], dimension + "." + key)
                  for key in indicators if key in supplied]
        if not values:
            raise ValueError("at least one indicator is required for %s" % dimension)
        result[dimension] = round(sum(values) / len(values), 2)
        result[dimension + "_indicators"] = len(values)
    return result


def aggregate_hx(dimension_scores: Mapping[str, Any],
                 weights: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Return weighted 0..100 HX index and validated dimension scores."""
    weights = weights or DEFAULT_WEIGHTS
    numerator = denominator = 0.0
    normalized: Dict[str, float] = {}
    for dimension in DIMENSIONS:
        if dimension not in dimension_scores:
            raise ValueError("missing dimension score: %s" % dimension)
        score = normalize_rating(dimension_scores[dimension], dimension)
        weight = _number(weights.get(dimension, 0.0), dimension + " weight")
        if weight < 0:
            raise ValueError("dimension weights cannot be negative")
        normalized[dimension] = score
        numerator += score * weight
        denominator += weight
    if denominator <= 0:
        raise ValueError("at least one dimension weight must be positive")
    return {"hx_index": round(numerator / denominator, 2),
            "dimension_scores": normalized,
            "dimension_weights": {k: float(weights.get(k, 0.0)) for k in DIMENSIONS}}


def sensitivity_normalize(intensity: Any, body_region: str,
                          reference_region: str = "Hand/Fingertip") -> Dict[str, float]:
    """Map a perceived intensity to a hand/fingertip-equivalent estimate.

    Equivalent intensity = observed intensity * reference sensitivity /
    target-region sensitivity. Values are clipped to 0..100.
    """
    if body_region not in BODY_REGION_SENSITIVITY:
        raise ValueError("unknown body region: %s" % body_region)
    if reference_region not in BODY_REGION_SENSITIVITY:
        raise ValueError("unknown reference region: %s" % reference_region)
    observed = normalize_rating(intensity, "intensity")
    factor = BODY_REGION_SENSITIVITY[reference_region] / BODY_REGION_SENSITIVITY[body_region]
    return {"observed_intensity": observed,
            "sensitivity_factor": round(factor, 4),
            "normalized_intensity": round(clamp(observed * factor), 2)}


def novelty_correct(rating: Any, session_index: Any, *, baseline: float = 50.0,
                    decay_rate: float = 0.35, correction_strength: float = 1.0) -> Dict[str, float]:
    """Discount novelty-related positive inflation using exponential decay.

    novelty_weight = exp(-decay_rate * (session_index - 1));
    corrected = rating - correction_strength * max(0, rating-baseline)
                * novelty_weight.
    Session index starts at 1. A correction strength of 0 disables adjustment.
    """
    raw = normalize_rating(rating, "rating")
    session = _number(session_index, "session_index")
    rate = _number(decay_rate, "decay_rate")
    strength = _number(correction_strength, "correction_strength")
    base = normalize_rating(baseline, "baseline")
    if session < 1 or rate < 0 or strength < 0:
        raise ValueError("session_index must be >=1; decay_rate and correction_strength >=0")
    weight = math.exp(-rate * (session - 1.0))
    adjustment = strength * max(0.0, raw - base) * weight
    return {"raw_rating": raw, "novelty_weight": round(weight, 6),
            "novelty_adjustment": round(adjustment, 2),
            "corrected_rating": round(clamp(raw - adjustment), 2)}


def longitudinal_correct(sessions: Sequence[Mapping[str, Any]], *,
                         baseline: float = 50.0, decay_rate: float = 0.35,
                         correction_strength: float = 1.0) -> Dict[str, Any]:
    """Correct a series of session ratings and summarize its corrected trend.

    Each item must contain ``rating``; optional ``session_index`` defaults to
    its one-based position. Input order is preserved.
    """
    corrected: List[Dict[str, float]] = []
    for position, item in enumerate(sessions, 1):
        if "rating" not in item:
            raise ValueError("each session requires rating")
        index = item.get("session_index", position)
        row = novelty_correct(item["rating"], index, baseline=baseline,
                              decay_rate=decay_rate,
                              correction_strength=correction_strength)
        row["session_index"] = float(index)
        corrected.append(row)
    values = [row["corrected_rating"] for row in corrected]
    return {"sessions": corrected,
            "corrected_mean": round(sum(values) / len(values), 2) if values else None,
            "corrected_change": round(values[-1] - values[0], 2) if len(values) > 1 else None}


def triangulation_audit(*, saq: Mapping[str, Any], behavioral: Mapping[str, Any],
                        physiological: Mapping[str, Any],
                        novelty_weight: float = 0.0) -> Dict[str, Any]:
    """Audit subjective ratings against task behavior and EDA/HRV response.

    Flags are evidence prompts, not diagnoses. EDA delta is percent change;
    HRV delta is percent change. Higher task-load SAQ plus slower completion,
    errors, hesitation, or arousal discordance can trigger review.
    """
    def get(mapping: Mapping[str, Any], key: str, default: float = 0.0) -> float:
        return _number(mapping.get(key, default), key)

    task_load = normalize_rating(saq.get("task_load", 0), "task_load")
    novelty = normalize_rating(saq.get("novelty", 0), "novelty")
    completion = max(0.0, get(behavioral, "completion_time_sec"))
    error_rate = clamp(get(behavioral, "error_rate_pct"))
    voluntary = max(0.0, get(behavioral, "voluntary_usage_sec"))
    hesitation = max(0.0, get(behavioral, "hesitation_events"))
    eda = get(physiological, "eda_delta_pct")
    hrv = get(physiological, "hrv_delta_pct")
    flags: List[str] = []
    if novelty >= 75 and (task_load >= 65 or error_rate >= 20 or hesitation >= 3):
        flags.append("NOVELTY_VS_COGNITIVE_OR_HESITATION_DISCREPANCY")
    if task_load >= 70 and (eda >= 15 or hrv <= -15):
        flags.append("HIGH_SAQ_LOAD_WITH_PHYSIOLOGICAL_AROUSAL")
    if task_load <= 35 and (eda >= 25 or hrv <= -25):
        flags.append("LOW_REPORTED_LOAD_WITH_HIGH_PHYSIOLOGICAL_RESPONSE")
    if completion > 0 and completion >= 120 and task_load < 40:
        flags.append("LOW_REPORTED_LOAD_WITH_LONG_COMPLETION_TIME")
    if voluntary < 10 and novelty >= 75:
        flags.append("HIGH_NOVELTY_WITH_LOW_VOLUNTARY_USE")
    if not flags:
        status = "no_threshold_discrepancy"
    else:
        status = "review_recommended"
    return {"status": status, "flags": flags,
            "inputs": {"task_load": task_load, "novelty": novelty,
                       "completion_time_sec": completion, "error_rate_pct": error_rate,
                       "voluntary_usage_sec": voluntary, "hesitation_events": hesitation,
                       "eda_delta_pct": eda, "hrv_delta_pct": hrv,
                       "novelty_weight": clamp(_number(novelty_weight, "novelty_weight"), 0, 1)},
            "interpretation": "Threshold-based research audit; inspect raw traces and participant context before inference."}


def evaluate(payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Evaluate one study session from a JSON-compatible payload."""
    ratings = payload.get("ratings")
    if not isinstance(ratings, Mapping):
        raise ValueError("payload.ratings must be an object")
    dimension_scores = score_dimensions(ratings)
    hx = aggregate_hx(dimension_scores, payload.get("weights"))
    session_index = payload.get("session_index", 1)
    novelty = novelty_correct(hx["hx_index"], session_index,
                              baseline=payload.get("novelty_baseline", 50),
                              decay_rate=payload.get("novelty_decay_rate", 0.35),
                              correction_strength=payload.get("novelty_correction_strength", 1.0))
    modality = payload.get("modality", "lra")
    if modality not in MODALITIES:
        raise ValueError("unsupported modality: %s" % modality)
    body_region = payload.get("body_region", "Hand/Fingertip")
    sensitivity = sensitivity_normalize(payload.get("perceived_intensity", 50), body_region)
    audit = triangulation_audit(saq={"task_load": ratings.get("cognitive", {}).get("task_load", 0),
                                     "novelty": payload.get("novelty_rating", hx["hx_index"])},
                                behavioral=payload.get("behavioral", {}),
                                physiological=payload.get("physiological", {}),
                                novelty_weight=novelty["novelty_weight"])
    return {"schema_version": "1.0", "study_id": payload.get("study_id", ""),
            "participant_id": payload.get("participant_id", ""),
            "session_index": session_index, "modality": modality,
            "body_region": body_region, "hx": hx,
            "novelty_correction": novelty, "sensitivity_calibration": sensitivity,
            "triangulation_audit": audit,
            "behavioral": dict(payload.get("behavioral", {})),
            "physiological": dict(payload.get("physiological", {}))}


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Felt-haptic HX profiling engine")
    parser.add_argument("input", nargs="?", help="JSON input file; reads stdin when omitted")
    args = parser.parse_args()
    if args.input:
        with open(args.input, "r", encoding="utf-8") as stream:
            payload = json.load(stream)
    else:
        import sys
        payload = json.load(sys.stdin)
    print(json.dumps(evaluate(payload), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

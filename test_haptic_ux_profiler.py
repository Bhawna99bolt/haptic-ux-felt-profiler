# Copyright (c) 2026 Bhawna Ahirwar | MIT License
"""Standard-library regression tests for haptic_ux_profiler."""
import unittest

import haptic_ux_profiler as profiler


class HapticUXProfilerTests(unittest.TestCase):
    def test_five_dimension_hx_aggregation(self):
        ratings = {
            "affect_emotion": {"enjoyment": 80, "valence": 60, "arousal": 70, "comfort": 90},
            "perception_embodiment": {"realism": 70, "harmony": 80, "agency": 60, "device_unawareness": 90},
            "cognitive": {"immersion": 80, "expressiveness": 70, "task_load": 50},
            "motivational": {"engagement": 90, "call_to_action": 70},
            "technical_quality": {"consistency": 80, "clarity": 90, "wearability": 70},
        }
        dimensions = profiler.score_dimensions(ratings)
        result = profiler.aggregate_hx(dimensions)
        self.assertEqual(len(result["dimension_scores"]), 5)
        self.assertAlmostEqual(result["hx_index"], 75.33, places=2)

    def test_novelty_bias_inflation_adjustment(self):
        first = profiler.novelty_correct(90, 1, baseline=50, decay_rate=0.5)
        later = profiler.novelty_correct(90, 5, baseline=50, decay_rate=0.5)
        self.assertLess(first["corrected_rating"], 90)
        self.assertGreater(later["corrected_rating"], first["corrected_rating"])
        self.assertAlmostEqual(first["corrected_rating"], 50.0)

    def test_body_region_tactile_sensitivity_normalization(self):
        hand = profiler.sensitivity_normalize(60, "Hand/Fingertip")
        torso = profiler.sensitivity_normalize(60, "Torso/Vest")
        self.assertEqual(hand["normalized_intensity"], 60.0)
        self.assertGreater(torso["normalized_intensity"], hand["normalized_intensity"])

    def test_saq_physiological_discrepancy_flagging(self):
        audit = profiler.triangulation_audit(
            saq={"task_load": 25, "novelty": 92},
            behavioral={"completion_time_sec": 165, "error_rate_pct": 28,
                        "voluntary_usage_sec": 5, "hesitation_events": 4},
            physiological={"eda_delta_pct": 32, "hrv_delta_pct": -27})
        self.assertEqual(audit["status"], "review_recommended")
        self.assertIn("NOVELTY_VS_COGNITIVE_OR_HESITATION_DISCREPANCY", audit["flags"])
        self.assertIn("LOW_REPORTED_LOAD_WITH_HIGH_PHYSIOLOGICAL_RESPONSE", audit["flags"])


if __name__ == "__main__":
    suite_result = unittest.main(verbosity=2, exit=False).result
    if suite_result.wasSuccessful():
        print("PASS: haptic-ux-felt-profiler PoC verified")
    else:
        raise SystemExit(1)

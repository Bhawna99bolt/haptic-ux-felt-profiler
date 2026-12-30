# Haptic UX Felt Profiler

**A zero-dependency Python and browser-based proof of concept for felt-haptic experience (HX) evaluation.**

Copyright (c) 2026 Bhawna Ahirwar | MIT License

## Overview

`haptic-ux-felt-profiler` combines a Python analytics engine, a standard-library `unittest` suite, and a self-contained browser research interface. It is intended for exploratory Haptic Experience (HX) research and pilot studies.

### Project files

| File | Purpose |
|---|---|
| `haptic_ux_profiler.py` | Python 3.8+ HX scoring, novelty correction, body-region calibration, and triangulation audit engine. |
| `test_haptic_ux_profiler.py` | Automated regression tests using Python's built-in `unittest`. |
| `index.html` | Standalone browser toolkit for entering study/session data and exporting JSON or CSV reports. |

## Requirements

- Python 3.8 or newer (tested in the project environment with Python 3.14.7).
- A modern browser for `index.html`.
- No third-party Python packages, JavaScript packages, build tools, or backend server are required.

## Quick start in VS Code (Windows PowerShell)

Open the extracted project folder in VS Code, then open **Terminal → New Terminal**.

```powershell
# Confirm Python is available
python --version

# Check Python syntax
python -m py_compile haptic_ux_profiler.py

# Run the automated tests
python -m unittest -v test_haptic_ux_profiler.py

# Run the engine using a JSON input file
python haptic_ux_profiler.py sample_input.json
```

The test suite should finish with `Ran 4 tests` and `OK`. When run directly as a script, the test file also prints:

```text
PASS: haptic-ux-felt-profiler PoC verified
```

## Python engine usage

The engine accepts one JSON object from a file or standard input and prints a JSON evaluation report to standard output.

### Example input

Save the following as `sample_input.json` in the project folder:

```json
{
  "study_id": "HX-PILOT-01",
  "participant_id": "P-001",
  "session_index": 1,
  "modality": "lra",
  "body_region": "Hand/Fingertip",
  "perceived_intensity": 60,
  "novelty_rating": 85,
  "novelty_baseline": 50,
  "novelty_decay_rate": 0.35,
  "novelty_correction_strength": 1.0,
  "ratings": {
    "affect_emotion": {
      "enjoyment": 80,
      "valence": 75,
      "arousal": 60,
      "comfort": 85
    },
    "perception_embodiment": {
      "realism": 75,
      "harmony": 80,
      "agency": 70,
      "device_unawareness": 65
    },
    "cognitive": {
      "immersion": 75,
      "expressiveness": 80,
      "task_load": 35
    },
    "motivational": {
      "engagement": 85,
      "call_to_action": 70
    },
    "technical_quality": {
      "consistency": 80,
      "clarity": 85,
      "wearability": 75
    }
  },
  "behavioral": {
    "completion_time_sec": 75,
    "error_rate_pct": 5,
    "voluntary_usage_sec": 45,
    "hesitation_events": 1
  },
  "physiological": {
    "eda_delta_pct": 8,
    "hrv_delta_pct": -4
  }
}
```

Run it:

```powershell
python haptic_ux_profiler.py sample_input.json
```

To pipe JSON through standard input instead:

```powershell
Get-Content .\sample_input.json -Raw | python haptic_ux_profiler.py
```

### Supported Python API

The module can also be imported by another Python script:

```python
import json
from haptic_ux_profiler import evaluate

with open("sample_input.json", "r", encoding="utf-8") as file:
    payload = json.load(file)

report = evaluate(payload)
print(json.dumps(report, indent=2))
```

Main public functions:

- `score_dimensions(ratings)` — calculates the mean indicator score for each HX dimension.
- `aggregate_hx(dimension_scores, weights=None)` — computes a weighted overall HX index.
- `novelty_correct(rating, session_index, ...)` — applies exponential novelty-bias decay.
- `longitudinal_correct(sessions, ...)` — corrects a sequence of session ratings and summarizes the trend.
- `sensitivity_normalize(intensity, body_region, ...)` — normalizes perceived intensity relative to a reference body region.
- `triangulation_audit(saq=..., behavioral=..., physiological=...)` — returns discrepancy flags for researcher review.
- `evaluate(payload)` — runs the complete single-session evaluation pipeline.

### Accepted values and scales

- HX indicator ratings and perceived intensity use a **0–100** scale.
- `modality`: `lra`, `erm`, `piezo`, `mid_air`, or `other`.
- `body_region`: `Hand/Fingertip`, `Forearm`, `Torso/Vest`, `Head/VR`, `Foot/Sole`, or `Mid-Air`.
- Behavioral fields: `completion_time_sec`, `error_rate_pct`, `voluntary_usage_sec`, and `hesitation_events`.
- Physiological fields: `eda_delta_pct` and `hrv_delta_pct`, expressed as percentage deltas supplied by the researcher.
- Optional dimension `weights` can be supplied as a mapping keyed by the five dimension names. Unspecified weights are treated as zero when a weights mapping is supplied; at least one weight must be positive.

## Five HX dimensions

| Dimension key | Indicators |
|---|---|
| `affect_emotion` | `enjoyment`, `valence`, `arousal`, `comfort` |
| `perception_embodiment` | `realism`, `harmony`, `agency`, `device_unawareness` |
| `cognitive` | `immersion`, `expressiveness`, `task_load` |
| `motivational` | `engagement`, `call_to_action` |
| `technical_quality` | `consistency`, `clarity`, `wearability` |

Each dimension score is the mean of the supplied indicators in that dimension. Each dimension must have at least one indicator. By default, the overall HX index is the unweighted mean of the five dimension scores; optional weights can change the aggregation.

## Browser researcher toolkit

1. Open `index.html` directly in Chrome, Edge, Firefox, or another modern browser. No server is required.
2. Enter study ID, participant ID, session number, haptic modality, body location, and perceived intensity.
3. Enter the 0–100 indicators for all five HX dimensions.
4. Enter behavioral measures and EDA/HRV percentage deltas.
5. Configure novelty baseline, decay rate, correction strength, and novelty rating.
6. Select **Evaluate session** to calculate the HX profile and show any triangulation flags.
7. Select **Add session to register** to retain the evaluated session in the current page's in-memory session list.
8. Select **Export JSON** or **Export CSV** to download the report.

The browser session register is held in memory only. Refreshing or closing the page clears it. Export reports before leaving the page.

## Interpretation and research limitations

This repository is a **research PoC**, not a validated psychometric instrument or clinical assessment tool.

- Body-region sensitivity coefficients are provisional relative factors, not universal physiological constants. Validate them for the target population, actuator, mounting method, and stimulus parameters.
- Novelty correction is a configurable exponential heuristic. Its baseline, decay rate, and correction strength should be estimated or justified using longitudinal participant data.
- Triangulation thresholds are screening prompts. A flag indicates that a researcher should inspect the underlying responses and signals; it does not establish deception, discomfort, stress, or any clinical condition.
- EDA and HRV depend on sensor quality, preprocessing, timing alignment, baseline selection, movement artifacts, and participant context. Store and inspect raw traces separately where possible.
- The browser tool and Python engine are independent implementations of the evaluation workflow. For a formal study, verify that their parameter settings and outputs are aligned before pooling data.
- Protect participant privacy. Use coded participant IDs and follow the study's consent, retention, and ethics requirements.

## Troubleshooting

**`python` is not recognized**

Install Python 3.8+ and ensure it is available on `PATH`. Restart the VS Code terminal after installation.

**`No such file or directory` when running the engine**

Make sure the terminal is in the folder containing `haptic_ux_profiler.py`, or provide the correct path to the JSON input file.

**The engine waits for input**

When no filename is supplied, the engine reads JSON from standard input. Provide a JSON file argument or pipe JSON into the command.

**The browser export is empty or unavailable**

Evaluate a session first. To export multiple sessions, add each evaluated session to the in-memory register before exporting.

## License

MIT License. Copyright (c) 2026 Bhawna Ahirwar.

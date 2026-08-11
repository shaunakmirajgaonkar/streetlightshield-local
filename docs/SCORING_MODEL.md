# Scoring Model

Failure priority combines four local evidence families:

- Citizen report volume: 35%
- Report severity: 20%
- Image-derived visual fault signal: 30%
- Electricity anomaly: 15%

The result is normalized to 0–100.

Bands:
- 0–29.9: Low
- 30–54.9: Moderate
- 55–74.9: High
- 75–100: Critical

These thresholds are operational heuristics and should be calibrated with real municipal maintenance outcomes before production use.

# tests/test_risk_logic.py

from types import SimpleNamespace

from app.routers.risk import compute_rule_based_risk, build_feature_vector


def make_reading(hr: float, ci: float):
    """
    Small helper to create a dummy 'reading' object
    compatible with what risk.py expects (attributes only).
    """
    return SimpleNamespace(
        fetal_heart_rate=hr,
        contraction_intensity=ci,
    )


def test_compute_rule_based_risk_no_readings():
    result = compute_rule_based_risk([])
    assert result["rule_risk_level"] == "unknown"
    assert result["rule_num_readings_used"] == 0
    assert result["rule_avg_heart_rate"] is None
    assert result["rule_avg_contraction_intensity"] is None


def test_compute_rule_based_risk_low():
    readings = [
        make_reading(140, 0.3),
        make_reading(138, 0.2),
        make_reading(142, 0.4),
    ]

    result = compute_rule_based_risk(readings)
    assert result["rule_risk_level"] == "low"
    assert result["rule_num_readings_used"] == 3
    assert 135 <= result["rule_avg_heart_rate"] <= 145
    assert 0.0 <= result["rule_avg_contraction_intensity"] <= 0.5


def test_compute_rule_based_risk_medium():
    # borderline HR and contraction
    readings = [
        make_reading(151, 0.4),
        make_reading(149, 0.6),
        make_reading(152, 0.55),
    ]

    result = compute_rule_based_risk(readings)
    assert result["rule_risk_level"] in ("medium", "high")
    assert result["rule_num_readings_used"] == 3


def test_compute_rule_based_risk_high():
    readings = [
        make_reading(170, 0.9),
        make_reading(165, 0.85),
        make_reading(172, 0.95),
    ]

    result = compute_rule_based_risk(readings)
    assert result["rule_risk_level"] == "high"
    assert result["rule_num_readings_used"] == 3


def test_build_feature_vector_works():
    readings = [
        make_reading(140, 0.3),
        make_reading(150, 0.7),
        make_reading(160, 0.9),
    ]

    features = build_feature_vector(readings)
    assert features is not None
    assert len(features) == 5

    avg_hr, avg_ci, hr_std, ci_std, num = features
    assert 140 <= avg_hr <= 160
    assert 0.3 <= avg_ci <= 0.9
    assert hr_std >= 0.0
    assert ci_std >= 0.0
    assert num == float(len(readings))

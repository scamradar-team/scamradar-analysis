import pytest
from pydantic import ValidationError

from app.analysis import AnalysisResult, Evidence, Rule, analyze_offer


@pytest.mark.parametrize(
    ("text", "rule_id", "fragment"),
    [
        ("Envíame tu contraseña para activar la cuenta.", "credential_request", "Envíame tu contraseña"),
        ("Comparte el código de verificación ahora.", "credential_request", "Comparte el código de verificación"),
        ("Actúa ahora o perderás esta oportunidad.", "time_pressure", "Actúa ahora"),
        ("La oferta expira en 24 horas.", "time_pressure", "expira en 24 horas"),
        ("Paga un anticipo para reservar el puesto.", "advance_or_off_channel_payment", "Paga un anticipo"),
        (
            "Transfiere el dinero a una cuenta personal.",
            "advance_or_off_channel_payment",
            "Transfiere el dinero a una cuenta personal",
        ),
    ],
)
def test_detects_each_rule_and_preserves_matching_evidence(text, rule_id, fragment):
    result = analyze_offer(text)

    assert rule_id in [rule.rule_id for rule in result.activated_rules]
    assert any(item.rule_id == rule_id and item.text == fragment for item in result.evidence)


def test_combines_rule_weights_and_caps_score_at_100():
    result = analyze_offer(
        "Envíame tu contraseña, actúa ahora y paga un anticipo para continuar."
    )

    assert result.final_score == 100
    assert {rule.rule_id for rule in result.activated_rules} == {
        "credential_request",
        "time_pressure",
        "advance_or_off_channel_payment",
    }


def test_single_rule_uses_its_weight_and_version_is_set():
    result = analyze_offer("Actúa ahora para completar la solicitud.")

    assert result.final_score == 20
    assert result.engine_version == "v1.0"


def test_repeated_matching_signal_does_not_duplicate_evidence_or_weight():
    result = analyze_offer("Actúa ahora y Actúa ahora.")

    assert result.final_score == 20
    assert len(result.activated_rules) == 1
    assert len(result.evidence) == 1


@pytest.mark.parametrize(
    "text",
    [
        "",
        "La oferta describe el horario, el salario y las responsabilidades.",
        "Puedes consultar los detalles en nuestra página oficial.",
        "Nunca compartas tu contraseña ni tus códigos de verificación.",
        "Never share your password or verification code.",
    ],
)
def test_benign_or_safety_advice_text_has_zero_score(text):
    result = analyze_offer(text)

    assert result.final_score == 0
    assert result.activated_rules == []
    assert result.evidence == []


def test_analysis_result_exposes_score_version_rules_and_evidence():
    result = analyze_offer("Send your password immediately.")
    serialized = result.model_dump()

    assert serialized["final_score"] == 50
    assert serialized["engine_version"] == "v1.0"
    assert serialized["activated_rules"][0]["weight"] == 50
    assert serialized["evidence"][0]["text"] == "Send your password"


def test_analysis_models_enforce_score_weight_and_evidence_constraints():
    with pytest.raises(ValidationError):
        Rule(rule_id="invalid", weight=101, description="Invalid weight")
    with pytest.raises(ValidationError):
        Evidence(rule_id="invalid", text="")
    with pytest.raises(ValidationError):
        AnalysisResult(final_score=-1, engine_version="v1")


def test_rejects_non_string_input():
    with pytest.raises(TypeError, match="text must be a string"):
        analyze_offer(None)

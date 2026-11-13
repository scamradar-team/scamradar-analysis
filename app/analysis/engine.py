import re
from collections.abc import Iterable

from app.analysis.models import AnalysisResult, Evidence, Rule

ENGINE_VERSION = "v1.0"

_RULES = (
    (
        Rule(
            rule_id="credential_request",
            weight=50,
            description="La oferta solicita credenciales o códigos de verificación.",
        ),
        (
            re.compile(
                r"\b(?:env[ií]a(?:me)?|manda(?:me)?|comparte(?:me)?|"
                r"facilita(?:me)?|proporciona(?:me)?|indica(?:me)?|"
                r"introduce|ingresa|revela|send|share|provide|enter|give me)"
                r"\b.{0,60}\b(?:tu\s+)?(?:contrase(?:ña|na)|clave|"
                r"credenciales|c[oó]digo(?:\s+de\s+verificaci[oó]n)?|"
                r"token|password|verification code|one[- ]time code|"
                r"login code)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    (
        Rule(
            rule_id="time_pressure",
            weight=20,
            description="La oferta usa presión temporal o urgencia.",
        ),
        (
            re.compile(
                r"\b(?:act[uú]a ahora|hazlo ahora|date prisa|"
                r"[uú]ltima oportunidad|de inmediato|inmediatamente|"
                r"solo por hoy|en las pr[oó]ximas \d+\s*(?:horas?|minutos?)|"
                r"(?:expira|vence) en\s+\d+\s*(?:horas?|minutos?)|"
                r"urgent(?:e|ly)?|act now|"
                r"limited time|within \d+\s*(?:hours?|minutes?))\b",
                re.IGNORECASE,
            ),
        ),
    ),
    (
        Rule(
            rule_id="advance_or_off_channel_payment",
            weight=40,
            description="La oferta solicita anticipos o pagos fuera del canal oficial.",
        ),
        (
            re.compile(
                r"\b(?:paga|pagar|p[aá]game|transfiere|transfi[eé]reme|"
                r"env[ií]a|deposita|send|pay|transfer)\b.{0,60}\b"
                r"(?:anticipo|adelanto|dep[oó]sito|transferencia|"
                r"cuenta personal|pago fuera de (?:la )?plataforma|"
                r"canal no oficial|gift cards?|cryptocurrency|"
                r"advance payment|personal account)\b"
                r"|\b(?:anticipo|adelanto|dep[oó]sito|transferencia|"
                r"pago fuera de (?:la )?plataforma|canal no oficial|"
                r"gift cards?|cryptocurrency|advance payment)\b"
                r".{0,60}\b(?:paga|pagar|transfiere|env[ií]a|"
                r"deposita|pay|transfer)\b",
                re.IGNORECASE,
            ),
        ),
    ),
)


def _find_matches(text: str, patterns: Iterable[re.Pattern[str]]) -> list[str]:
    matches: list[str] = []
    for pattern in patterns:
        for match in pattern.finditer(text):
            fragment = match.group(0).strip()
            prefix = text[max(0, match.start() - 20) : match.start()]
            if re.search(r"\b(?:no|nunca|jam[aá]s|never|don't)\s*$", prefix, re.IGNORECASE):
                continue
            if fragment not in matches:
                matches.append(fragment)
    return matches


def analyze_offer(text: str) -> AnalysisResult:
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    activated_rules: list[Rule] = []
    evidence: list[Evidence] = []
    for rule, patterns in _RULES:
        matches = _find_matches(text, patterns)
        if matches:
            activated_rules.append(rule)
            evidence.extend(Evidence(rule_id=rule.rule_id, text=item) for item in matches)

    # Las señales no deben interpretarse aisladamente como prueba de fraude.
    # El resultado no certifica seguridad.
    score = min(100, sum(rule.weight for rule in activated_rules))
    return AnalysisResult(
        final_score=score,
        engine_version=ENGINE_VERSION,
        evidence=evidence,
        activated_rules=activated_rules,
    )

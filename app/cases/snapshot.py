from datetime import datetime
from uuid import UUID, uuid4, uuid5

from app.analysis.engine import analyze_offer

MEDIUM_FROM = 40
HIGH_FROM = 70


def build_snapshot(case_id: str, text: str, completed_at: datetime, history=None) -> dict:
    result = analyze_offer(text)
    analysis_id = str(uuid4())
    descriptions = {rule.rule_id: rule.description for rule in result.activated_rules}
    evidence = [
        {"id": str(uuid5(UUID(analysis_id), str(index))), "rule_id": item.rule_id,
         "description": descriptions[item.rule_id], "excerpt": item.text}
        for index, item in enumerate(result.evidence)
    ]
    rules = [
        {"id": rule.rule_id, "version": result.engine_version, "description": rule.description,
         "weight": rule.weight, "evidence_ids": [item["id"] for item in evidence if item["rule_id"] == rule.rule_id]}
        for rule in result.activated_rules
    ]
    band = "HIGH" if result.final_score >= HIGH_FROM else "MEDIUM" if result.final_score >= MEDIUM_FROM else "LOW"
    pending = [_history_item(item) for item in history.pending] if history else []
    validated = [_history_item(item) for item in history.validated] if history else []
    return {
        "id": analysis_id, "case_id": case_id, "score": result.final_score, "band": band,
        "rules_version": result.engine_version, "thresholds": {"medium_from": MEDIUM_FROM, "high_from": HIGH_FROM},
        "activated_rules": rules, "evidence": evidence,
        "pending_reports": pending, "validated_reports": validated,
        "pending_report_count": history.pending_count if history else 0,
        "validated_report_count": history.validated_count if history else 0,
        "total_report_count": history.total_count if history else 0,
        "completed_at": completed_at.isoformat().replace("+00:00", "Z"),
    }


def _history_item(item):
    return {
        "report_id": item.report_id, "title": item.title, "description": item.description,
        "evidence_references": list(item.evidence_references),
    }

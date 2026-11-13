from pydantic import BaseModel, ConfigDict, Field


class Rule(BaseModel):
    model_config = ConfigDict(frozen=True)

    rule_id: str
    weight: int = Field(ge=0, le=100)
    description: str


class Evidence(BaseModel):
    rule_id: str
    text: str = Field(min_length=1)


class AnalysisResult(BaseModel):
    final_score: int = Field(ge=0, le=100)
    engine_version: str
    evidence: list[Evidence] = Field(default_factory=list)
    activated_rules: list[Rule] = Field(default_factory=list)

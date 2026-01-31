from pydantic import BaseModel


class AuditUploadResponse(BaseModel):
    audit_id: str
    filename: str
    question_count: int
    questions: list[dict]


class AnalyzeRequest(BaseModel):
    policy_categories: list[str] | None = None


class SettingsUpdate(BaseModel):
    llm_provider: str | None = None
    llm_model: str | None = None
    openai_api_key: str | None = None
    gemini_api_key: str | None = None


class QuestionOverrideRequest(BaseModel):
    user_override: str  # "yes" or "no"
    override_note: str = ""


class BulkOverrideRequest(BaseModel):
    override_value: str  # "yes" or "no"


class FollowupAnswerRequest(BaseModel):
    answer: str
    followup_question: str = ""  # The question that was asked (for context tracking)

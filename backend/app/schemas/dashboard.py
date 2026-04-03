from pydantic import BaseModel


class DashboardSummary(BaseModel):
    pending_review_count: int
    failed_count: int
    uploaded_today_count: int
    latest_documents: list[dict]


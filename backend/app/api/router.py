from fastapi import APIRouter

from app.api.routes import accounting, activity, auth, counterparties, dashboard, documents, jobs, payments, settings, users


api_router = APIRouter()
api_router.include_router(accounting.router, prefix="/accounting", tags=["accounting"])
api_router.include_router(activity.router, prefix="/activity", tags=["activity"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
api_router.include_router(counterparties.router, prefix="/counterparties", tags=["counterparties"])
api_router.include_router(payments.router, prefix="/payments", tags=["payments"])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"])
api_router.include_router(users.router, prefix="/users", tags=["users"])

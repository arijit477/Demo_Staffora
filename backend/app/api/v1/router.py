"""Top-level API v1 router."""

from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.modules.attendance.router import router as attendance_router
from app.modules.auth.router import router as auth_router
from app.modules.billing.router import router as billing_router
from app.modules.businesses.router import router as businesses_router
from app.modules.compliance.router import router as compliance_router
from app.modules.contracts.router import router as contracts_router
from app.modules.documents.router import router as documents_router
from app.modules.employees.router import router as employees_router
from app.modules.leave_management.router import router as leave_router
from app.modules.notifications.router import router as notifications_router
from app.modules.reminders.router import router as reminders_router
from app.modules.scheduling.router import router as scheduling_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(businesses_router)
api_v1_router.include_router(employees_router)
api_v1_router.include_router(contracts_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(compliance_router)
api_v1_router.include_router(reminders_router)
api_v1_router.include_router(scheduling_router)
api_v1_router.include_router(attendance_router)
api_v1_router.include_router(leave_router)
api_v1_router.include_router(billing_router)
api_v1_router.include_router(notifications_router)

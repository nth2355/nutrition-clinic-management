from fastapi import APIRouter

from app.api.v1.health import router as health_router


api_router = APIRouter()
api_router.include_router(health_router)

from app.modules.auth.router import router as auth_router
api_router.include_router(auth_router)

from app.modules.administration.router import router as admin_router
api_router.include_router(admin_router)

from app.modules.clinic.router import router as clinic_router
api_router.include_router(clinic_router)

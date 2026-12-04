from fastapi import APIRouter

from app.api.v1 import admin, analysis, auth, crops, farms, records, users

api_router = APIRouter(prefix="/api/v1")
for r in (auth.router, users.router, farms.router, crops.router, analysis.router, records.router, admin.router):
    api_router.include_router(r)

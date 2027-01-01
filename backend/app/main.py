import app.db.models
from fastapi import FastAPI, Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from app.api.v1.router import api_router
from app.core.config import get_settings

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.2.0", docs_url="/docs", openapi_url="/openapi.json")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    if get_settings().secure_cookie and request.url.scheme != "https":
        return JSONResponse(status_code=400, content={"error": {"code": "https_required", "message": "HTTPS required"}})
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith(("/api/v1/auth", "/api/v1/admin", "/api/v1/clinic")):
        response.headers["Cache-Control"] = "no-store"
    if get_settings().secure_cookie:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return JSONResponse(status_code=exc.status_code, headers=exc.headers,
                        content={"error": {"code": str(exc.status_code), "message": str(exc.detail)}})


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # Pydantic input/ctx may include password values; never serialize them.
    fields = [".".join(str(item) for item in error["loc"]) for error in exc.errors()]
    return JSONResponse(status_code=422, content={"error": {
        "code": "validation_error", "message": "Invalid request fields", "fields": fields}})


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return JSONResponse(status_code=409, content={"error": {
        "code": "conflict", "message": "Data conflicts with an existing record or constraint"}})


app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list,
                   allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                   allow_headers=["Content-Type", "X-CSRF-Token"])
app.include_router(api_router, prefix=settings.api_v1_prefix)

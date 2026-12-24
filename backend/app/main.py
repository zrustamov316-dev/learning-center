import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .auth import router as auth_router
from .learning import router as learning_router
from .teacher import router as teacher_router
from .progress import router as progress_router
from .payments_admin import router as payments_admin_router
from .extra_notifications import router as extra_notifications_router

app = FastAPI(title="Learning Center API", version="0.1.0")
allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(learning_router)
app.include_router(teacher_router)
app.include_router(progress_router)
app.include_router(payments_admin_router)
app.include_router(extra_notifications_router)


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


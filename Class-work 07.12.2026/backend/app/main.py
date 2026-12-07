import uuid
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.metrics import AUTH_FAILURES_TOTAL, PrometheusMiddleware, metrics_response
from app.models import CourseCreate, LoginRequest, PresignUploadRequest, TokenResponse
from app.security import create_access_token, get_current_user, require_roles, verify_password
from app.storage import generate_presigned_upload_url

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(PrometheusMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory demo store (mirrors database/seed.sql for lightweight standalone execution)
DEMO_USERS = {
    "admin@cloud-lms.local": {
        "id": "11111111-1111-1111-1111-111111111111",
        "email": "admin@cloud-lms.local",
        "full_name": "System Administrator",
        "password": "Password123!",
        "role": "admin",
        "mfa_enabled": True,
    },
    "instructor@cloud-lms.local": {
        "id": "22222222-2222-2222-2222-222222222222",
        "email": "instructor@cloud-lms.local",
        "full_name": "Dr. Elena Rostova",
        "password": "Password123!",
        "role": "instructor",
        "mfa_enabled": True,
    },
    "student@cloud-lms.local": {
        "id": "33333333-3333-3333-3333-333333333333",
        "email": "student@cloud-lms.local",
        "full_name": "Max Mustermann",
        "password": "Password123!",
        "role": "student",
        "mfa_enabled": False,
    },
}

DEMO_COURSES = [
    {
        "id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        "title": "Cloud Computing Fundamentals",
        "description": "Service models (IaaS, PaaS, SaaS), deployment models, containers, storage, and observability.",
        "instructor": "Dr. Elena Rostova",
        "is_published": True,
    },
    {
        "id": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        "title": "Distributed Systems & Reliability",
        "description": "Fault tolerance, replication, backups, and SLA/SLO engineering.",
        "instructor": "Dr. Elena Rostova",
        "is_published": True,
    },
]


@app.get("/health")
def health_check():
    return {"status": "ok", "service": settings.app_name, "environment": settings.app_env}


@app.get("/metrics")
def prometheus_metrics():
    return metrics_response()


@app.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    user = DEMO_USERS.get(payload.email.lower())
    if not user or payload.password != user["password"]:
        AUTH_FAILURES_TOTAL.labels(reason="invalid_credentials").inc()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Simulated MFA verification check for MFA-enabled accounts
    if user["mfa_enabled"] and payload.mfa_code != "123456":
        AUTH_FAILURES_TOTAL.labels(reason="invalid_mfa").inc()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA verification required (use code 123456 in demo)",
        )

    token = create_access_token(subject=user["id"], role=user["role"], email=user["email"])
    return TokenResponse(
        access_token=token,
        role=user["role"],
        full_name=user["full_name"],
    )


@app.get("/auth/me")
def me(current_user: dict = Depends(get_current_user)):
    return {"user": current_user}


@app.get("/courses")
def list_courses(current_user: dict = Depends(get_current_user)):
    return {"courses": DEMO_COURSES, "requested_by": current_user["email"]}


@app.post("/courses", status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreate,
    current_user: dict = Depends(require_roles("instructor", "admin")),
):
    new_course = {
        "id": str(uuid.uuid4()),
        "title": payload.title,
        "description": payload.description,
        "instructor": current_user["email"],
        "is_published": True,
    }
    DEMO_COURSES.append(new_course)
    return {"course": new_course}


@app.post("/storage/presign-upload")
def presign_upload(
    payload: PresignUploadRequest,
    current_user: dict = Depends(get_current_user),
):
    presigned = generate_presigned_upload_url(
        filename=payload.filename,
        content_type=payload.content_type,
        folder=payload.folder,
    )
    return {"upload": presigned, "uploaded_by": current_user["sub"]}


@app.post("/admin/backup-trigger")
def trigger_backup(current_user: dict = Depends(require_roles("admin"))):
    return {
        "status": "scheduled",
        "target": "postgresql + object-storage",
        "triggered_by": current_user["email"],
    }

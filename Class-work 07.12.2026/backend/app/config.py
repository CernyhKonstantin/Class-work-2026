import os
from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "Cloud LMS API"
    app_env: str = os.getenv("APP_ENV", "development")
    database_url: str = os.getenv(
        "DATABASE_URL", "postgresql://lms_admin:change_me_in_prod@localhost:5432/cloud_lms"
    )
    jwt_secret_key: str = os.getenv(
        "JWT_SECRET_KEY", "super-secret-dev-key-replace-in-production"
    )
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    storage_endpoint: str = os.getenv("STORAGE_ENDPOINT", "http://localhost:9000")
    storage_bucket: str = os.getenv("STORAGE_BUCKET", "lms-course-materials")
    storage_access_key: str = os.getenv("STORAGE_ACCESS_KEY", "lms_storage_admin")
    storage_secret_key: str = os.getenv("STORAGE_SECRET_KEY", "change_me_storage_secret")


settings = Settings()

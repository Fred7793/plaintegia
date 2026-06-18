from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    database_url: str = "sqlite:///./data/complaints.db"
    ml_model_path: str = "./ml/models/xgb_scorer.joblib"
    secret_key: str = "changeme_in_production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480  # 8h
    environment: str = "development"
    redis_url: str = ""
    sentry_dsn: str = ""

    class Config:
        env_file = ".env"


settings = Settings()

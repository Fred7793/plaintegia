from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    database_url: str = "sqlite:////data/complaints.db"
    ml_model_path: str = "/ml/models/xgb_scorer.joblib"
    environment: str = "development"

    class Config:
        env_file = ".env"


settings = Settings()

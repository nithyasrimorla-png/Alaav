
import os


class Settings:
    def __init__(self) -> None:
        self.repo_backend = os.getenv("REPO_BACKEND", "memory")
        self.shared_secret = os.getenv("SHARED_SECRET", "")
        self.cors_origin = os.getenv(
            "CORS_ORIGIN",
            "https://super-fiesta-wr6q9v6xrvq9cg6xj-5173.app.github.dev",
        )
        self.bedrock_enabled = os.getenv("BEDROCK_ENABLED", "false").lower() == "true"
        self.transcribe_enabled = os.getenv("TRANSCRIBE_ENABLED", "false").lower() == "true"
        self.bedrock_region = os.getenv("BEDROCK_REGION", "ap-south-1")
        self.bedrock_model_id = os.getenv("BEDROCK_MODEL_ID", "")


settings = Settings()

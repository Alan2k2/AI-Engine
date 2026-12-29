import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"

load_dotenv(ENV_FILE)


class Settings:
    HOST: str = os.getenv("AI_ENGINE_HOST", "0.0.0.0")
    PORT: int = int(os.getenv("AI_ENGINE_PORT", "8000"))
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
    SESSION_TTL_SECONDS: int = int(os.getenv("SESSION_TTL_SECONDS", "86400"))

    # Laravel <-> AI Engine Integration & Secrets
    LARAVEL_BASE_URL: str = os.getenv("LARAVEL_BASE_URL", "http://127.0.0.1:8001")
    LARAVEL_CALLBACK_URL: str = os.getenv(
        "LARAVEL_CALLBACK_URL", "http://127.0.0.1:8001/api/webhooks/ai-report"
    )
    LARAVEL_API_KEY: str = os.getenv("LARAVEL_API_KEY", "laravel_ai_secret_key_change_me")
    LARAVEL_CALLBACK_SECRET: str = os.getenv(
        "LARAVEL_CALLBACK_SECRET", "laravel_webhook_hmac_secret_change_me"
    )

    STANDARD_DAILY_HOURS: float = float(os.getenv("STANDARD_DAILY_HOURS", "8.0"))
    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173"
        ).split(",")
        if o.strip()
    ]

    # SMTP Auto-Mail Configuration
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM_EMAIL: str = os.getenv("SMTP_FROM_EMAIL", "ai-agent@company.com")
    SMTP_USE_TLS: bool = os.getenv("SMTP_USE_TLS", "true").lower() == "true"

    def save_to_env(self) -> None:
        lines = [
            f"AI_ENGINE_HOST={self.HOST}",
            f"AI_ENGINE_PORT={self.PORT}",
            f"REDIS_URL={self.REDIS_URL}",
            f"SESSION_TTL_SECONDS={self.SESSION_TTL_SECONDS}",
            f"LARAVEL_BASE_URL={self.LARAVEL_BASE_URL}",
            f"LARAVEL_CALLBACK_URL={self.LARAVEL_CALLBACK_URL}",
            f"LARAVEL_API_KEY={self.LARAVEL_API_KEY}",
            f"LARAVEL_CALLBACK_SECRET={self.LARAVEL_CALLBACK_SECRET}",
            f"STANDARD_DAILY_HOURS={self.STANDARD_DAILY_HOURS}",
            f"CORS_ORIGINS={','.join(self.CORS_ORIGINS)}",
            f"SMTP_HOST={self.SMTP_HOST}",
            f"SMTP_PORT={self.SMTP_PORT}",
            f"SMTP_USER={self.SMTP_USER}",
            f"SMTP_PASSWORD={self.SMTP_PASSWORD}",
            f"SMTP_FROM_EMAIL={self.SMTP_FROM_EMAIL}",
            f"SMTP_USE_TLS={'true' if self.SMTP_USE_TLS else 'false'}",
        ]
        ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


settings = Settings()

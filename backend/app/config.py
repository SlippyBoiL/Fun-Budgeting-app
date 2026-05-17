from dataclasses import dataclass
import os
from pathlib import Path


def _load_dotenv(path: Path = Path(".env")) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _bool_from_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


_load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Runtime configuration loaded from environment variables.

    Plaid credentials intentionally live only on the backend. The Android app
    calls this server and never receives client secrets or Plaid access tokens.
    """

    app_name: str = os.getenv("APP_NAME", "Fun Budgeting API")
    database_path: Path = Path(os.getenv("DATABASE_PATH", "fun_budgeting.db"))
    plaid_environment: str = os.getenv("PLAID_ENV", "sandbox")
    plaid_client_id: str | None = os.getenv("PLAID_CLIENT_ID")
    plaid_secret: str | None = os.getenv("PLAID_SECRET")
    plaid_access_token: str | None = os.getenv("PLAID_ACCESS_TOKEN")
    demo_mode: bool = _bool_from_env("DEMO_MODE", True)


settings = Settings()

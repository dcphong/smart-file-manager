from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Smart File Manager"
    root_dir: Path = Path("../sample_data").resolve()
    db_path: Path = Path("./data/sfm.db").resolve()
    frontend_dist: Path = Path("../frontend/dist").resolve()

    model_config = SettingsConfigDict(env_prefix="SFM_", env_file=".env", extra="ignore")


settings = Settings()

from pydantic_settings import BaseSettings
import os


class Settings(BaseSettings):
    PROJECT_NAME: str = "Design Analysis Service"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    # File storage paths
    UPLOAD_FOLDER: str = os.path.join(os.getcwd(), "uploads")
    RESULTS_FOLDER: str = os.path.join(os.getcwd(), "results")
    REPORTS_FOLDER: str = os.path.join(os.getcwd(), "reports")
    TEMP_FOLDER: str = os.path.join(os.getcwd(), "temp")

    # Maximum size (in bytes) accepted for a single uploaded file (default 10 MB)
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024

    # Figma API settings
    FIGMA_ACCESS_TOKEN: str = ""  # Default empty, should be set in .env
    FIGMA_API_BASE_URL: str = "https://api.figma.com/v1"

    class Config:
        env_file = ".env"


settings = Settings()

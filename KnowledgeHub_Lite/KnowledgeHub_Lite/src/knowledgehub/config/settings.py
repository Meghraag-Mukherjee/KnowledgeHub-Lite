import os
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[3]

load_dotenv(ROOT / ".env")


class Settings:

    PROJECT_NAME = "KnowledgeHub Lite"

    ENVIRONMENT = os.getenv(
        "ENVIRONMENT",
        "development"
    )

    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

    GEMINI_MODEL = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    EMBEDDING_MODEL = os.getenv(
        "EMBEDDING_MODEL",
        "gemini-embedding-001"
    )

    CHROMA_PATH = ROOT / "chroma_db"

    COLLECTION_NAME = "knowledgehub_v2"

    MAX_TOOL_CALLS = 5

    MAX_GRAPH_STEPS = 15


settings = Settings()
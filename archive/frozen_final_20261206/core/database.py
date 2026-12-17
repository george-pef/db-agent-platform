import os
from typing import List
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from dotenv import load_dotenv

load_dotenv()


def get_db_engine():
    url = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER", "dbagent"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "thesis_db")
    )
    return create_engine(url)


def get_schema_name() -> str:
    return os.getenv("DB_NAME", "thesis_db")


def load_docs_from_env() -> List[str]:
    """
    Reads DOCS_DIR from .env and returns a list of all readable
    file paths found there (.txt, .md, .pdf, .doc, .docx).
    """
    docs_dir = os.getenv("DOCS_DIR", "")
    if not docs_dir:
        return []
    if not os.path.isdir(docs_dir):
        raise ValueError(f"DOCS_DIR '{docs_dir}' does not exist or is not a directory.")

    allowed_extensions = {".txt", ".md", ".pdf", ".doc", ".docx"}
    return [
        os.path.join(docs_dir, f)
        for f in os.listdir(docs_dir)
        if os.path.splitext(f)[1].lower() in allowed_extensions
    ]
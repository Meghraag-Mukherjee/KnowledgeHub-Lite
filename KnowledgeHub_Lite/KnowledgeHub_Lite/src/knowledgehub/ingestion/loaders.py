from pathlib import Path

from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
)
from knowledgehub.ingestion.metadata import normalize_metadata


def load_document(file_path: str):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    if path.suffix.lower() == ".pdf":
        loader = PyPDFLoader(str(path))

    elif path.suffix.lower() == ".txt":
        loader = TextLoader(str(path), encoding="utf-8")

    else:
        raise ValueError(f"Unsupported file type: {path.suffix}")

    documents = loader.load()

    for doc in documents:
        doc.metadata["document_id"] = path.stem
        doc.metadata["source"] = str(path)

        if "page" in doc.metadata:
            doc.metadata["page"] += 1

    #return documents
    return normalize_metadata(documents, file_path)
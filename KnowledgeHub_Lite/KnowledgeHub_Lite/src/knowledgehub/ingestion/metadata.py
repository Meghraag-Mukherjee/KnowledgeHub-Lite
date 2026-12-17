import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]

METADATA_FILE = (
    ROOT / "data" / "metadata" / "document_metadata.json"
)


def normalize_metadata(documents, file_path):

    with open(METADATA_FILE, encoding="utf-8") as f:
        records = json.load(f)

    path = Path(file_path)

    # Match the actual filename to the metadata manifest.
    record = next(
        (
            item for item in records
            if Path(item["file_pdf"]).name == path.name
        ),
        None
    )

    if record is None:
        raise ValueError(
            f"Metadata not found for: {path.name}"
        )

    # ChromaDB metadata values must not contain None.
    metadata = {
        key: value
        for key, value in record.items()
        if value is not None
        and key not in ("file_pdf", "file_txt_mirror")
    }

    for doc in documents:
        doc.metadata.update(metadata)

    return documents
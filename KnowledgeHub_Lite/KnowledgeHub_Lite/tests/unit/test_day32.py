import pytest

from langchain_core.documents import Document

from knowledgehub.ingestion.loaders import load_document
from knowledgehub.ingestion.chunking import chunk_documents


# Test 1: Document loading
def test_document_loading():

    from pathlib import Path

    root = Path(__file__).resolve().parents[2]

    file = (
        root / "data/raw/historical_claims/HIST-001.pdf"
    )

    documents = load_document(str(file))

    assert len(documents) > 0
    assert documents[0].page_content


# Test 2: Metadata validation
def test_metadata():

    from pathlib import Path

    root = Path(__file__).resolve().parents[2]

    file = (
        root / "data/raw/policies/POL-001_comprehensive_motor_policy.pdf"
    )

    documents = load_document(str(file))

    metadata = documents[0].metadata

    required = [
        "document_id",
        "source_type",
        "title",
        "version",
        "department",
        "access_level"
    ]

    for field in required:
        assert metadata.get(field)


# Test 3: Chunking
def test_chunking():

    documents = [
        Document(
            page_content="Motor insurance coverage. " * 100,
            metadata={"document_id": "POL-001"}
        )
    ]

    chunks = chunk_documents(
        documents,
        chunk_size=500,
        chunk_overlap=100
    )

    assert len(chunks) > 1

    assert all(
        len(chunk.page_content) <= 500
        for chunk in chunks
    )


# Test 4: Missing file
def test_missing_file():

    with pytest.raises(FileNotFoundError):
        load_document("missing.pdf")
from pathlib import Path

from knowledgehub.ingestion.loaders import load_document
from knowledgehub.ingestion.chunking import chunk_documents
from knowledgehub.ingestion.indexer import index_documents


def run_ingestion(data_path):

    files = sorted(Path(data_path).rglob("*.pdf"))

    documents = []
    failed_files = []

    for file in files:
        try:
            loaded = load_document(str(file))
            documents.extend(loaded)

        except Exception as e:
            failed_files.append({
                "file": str(file),
                "error": str(e)
            })

    if not documents:
        raise ValueError("No documents loaded successfully")

    chunks = chunk_documents(
        documents,
        chunk_size=500,
        chunk_overlap=100
    )

    vectorstore = index_documents(chunks)

    report = {
        "total_files": len(files),
        "loaded_files": len(files) - len(failed_files),
        "failed_files": failed_files,
        "documents": len(documents),
        "chunks": len(chunks),
        "stored_chunks": vectorstore._collection.count()
    }

    return report
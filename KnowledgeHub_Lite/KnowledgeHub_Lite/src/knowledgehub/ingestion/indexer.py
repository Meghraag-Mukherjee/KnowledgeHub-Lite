import time
from collections import defaultdict

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

from knowledgehub.config.settings import settings


def get_embeddings():

    return GoogleGenerativeAIEmbeddings(
        model=settings.EMBEDDING_MODEL,
        google_api_key=settings.GOOGLE_API_KEY
    )


def get_vectorstore():

    return Chroma(
        collection_name=settings.COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(settings.CHROMA_PATH)
    )


def index_documents(chunks):

    if not chunks:
        raise ValueError("No chunks provided for indexing")

    vectorstore = get_vectorstore()

    batch_size = 20
    chunk_counters = defaultdict(int)

    for i in range(0, len(chunks), batch_size):

        batch = chunks[i:i + batch_size]

        ids = []

        for chunk in batch:

            document_id = chunk.metadata["document_id"]

            chunk_number = chunk_counters[document_id]

            ids.append(
                f"{document_id}_{chunk_number}"
            )

            chunk_counters[document_id] += 1

        vectorstore.add_documents(
            documents=batch,
            ids=ids
        )

        print(
            f"Indexed {min(i + batch_size, len(chunks))}/{len(chunks)}"
        )

        if i + batch_size < len(chunks):
            time.sleep(60)

    return vectorstore
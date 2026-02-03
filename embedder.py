from pathlib import Path
import numpy as np
import requests,json
import weaviate
from weaviate.classes.config import Property, DataType
from sentence_transformers import SentenceTransformer
from chunker import chunk_document

model = SentenceTransformer("all-MiniLM-L6-v2")

def embed_to_vector(text: str):
    return model.encode(text).tolist()


def embed_data_in_db(DOCUMENT_PATH, model = model, collection_name = "pdf_rag"):

    client = weaviate.connect_to_local(
        host="localhost",
        port=8080,
    )

    try:
        documents = client.collections.get(collection_name)
    except Exception:
        documents = client.collections.create(
            name=collection_name,
            properties=[
                Property(name="chunk", data_type=DataType.TEXT),
                Property(name="context", data_type=DataType.TEXT),
                Property(name="source", data_type=DataType.TEXT)
            ],
            vectorizer_config=None,
        )

    print("Connected:", client.is_connected())
    print("Ready:", client.is_ready())

    try:
        chunks, contexts, sources = chunk_document(DOCUMENT_PATH)

        for chunk, context, source in zip(chunks, contexts, sources):
            embedding = embed_to_vector(chunk)

            documents.data.insert(
                properties={
                    "chunk": chunk,
                    "context": context,
                    "source": json.dumps(source) if isinstance(source, dict) else str(source)
                },
                vector=embedding
            )

        print("Inserted", len(chunks), "chunks into Weaviate.")
    finally:
        client.close()

if(__name__=="__main__"):
    DOCUMENT_PATH = Path("./data/NVIDIAAn.pdf")
    # chunks,contexts = chunk_document(DOCUMENT_PATH)
    embed_data_in_db(DOCUMENT_PATH)
import json
import weaviate
from sentence_transformers import SentenceTransformer
from weaviate.classes.query import MetadataQuery

model = SentenceTransformer("all-MiniLM-L6-v2")

def search_in_db(query: str, limit: int = 5, collection_name = "pdf_rag", method = "hybrid"):
    client = weaviate.connect_to_local(
        host="localhost",
        port=8080
    )

    collection = client.collections.get(collection_name)

    vector = model.encode(query).tolist()

    if(method=="hybrid"):
        results = collection.query.hybrid(
            query=query,
            vector=vector,
            alpha=0.7,
            return_metadata=MetadataQuery(score=True, explain_score=True, distance=True),
            limit=limit,
        )
    elif (method == "semantic"):
        results = collection.query.near_vector(
            near_vector=vector,
            limit=limit,
            return_metadata=MetadataQuery(distance=True, score=True)
        )
    else:
        results = collection.query.near_text(
            query=query,
            limit=limit,
            return_metadata=MetadataQuery(distance=True, score=True)
        )

    output = []
    for o in results.objects:
        source = json.loads(o.properties["source"])   # convert string → dict
        document_name = source["document_name"]
        page_number = source["page_number"]
        line_number = source["line_number"]
        score = o.metadata.score
        output.append({
            "chunk": o.properties.get("chunk"),
            "context": o.properties.get("context"),
            "document_name":document_name,
            "page_number":page_number,
            "line_number":line_number,
            "score": score
        })

    client.close()
    return output

if(__name__=="__main__"):
    for i in search_in_db("GAAP Q4 FY25 earning"):
        print(i)
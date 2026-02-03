import os
import re
from openai import OpenAI
from dotenv import load_dotenv
from retriever import search_in_db

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)

def process_query(query:str):
    retrieved_info = search_in_db(query)
    processed_array = []
    for retrieved in retrieved_info:
        chunk = f"""
Document: {retrieved["document_name"]}\n
Page: {retrieved["page_number"]}\n
Context: {retrieved["context"]}
"""
        processed_array.append(chunk)
    
    context_text = "\n\n---\n\n".join(processed_array)

    processed_query = f"""
    You are given retrieved context chunks from documents.

=== Retrieved Context ===
{context_text}
=== Task ===
    Answer the following question USING ONLY the above context.
Wherever you use a fact, cite the source like:
Document: DOCUMENT_NAME, Page: PAGE_NUMBER, Context: Context
If the answer cannot be found, say you don’t know.

Question:
{query}
"""
    return processed_query

def process_LLM_output(s: str) -> dict:

    pattern = r"Document:\s*(.*?),\s*Page:\s*(\d+),\s*Answer:\s*(.*)"
    match = re.match(pattern, s)

    if not match:
        raise ValueError("String format does not match expected pattern.")

    document, page, answer = match.groups()
    return {
        "document": document.strip(),
        "page": int(page),
        "answer": answer.strip()
    }

def get_LLM_search_result(query: str):
    system_prompt = """
You are an accurate retrieval-augmented assistant. 
Only answer based on provided context.
The context is provided in following format:
[Document: DOCUMENT_NAME, Page: PAGE_NUMBER, Context: Context]
Answer in following format with citation using:
Document: DOCUMENT_NAME, Page: PAGE_NUMBER, Answer: ANSWER
If you dont find the answer in the context just say that This information is not provided in the given context
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
            messages=[
                {"role": "system","content": system_prompt},
                {"role": "user", "content": process_query(query)}],
            temperature=0.2
    )
    LLM_response = process_LLM_output(response.choices[0].message.content)
    citation = {
        "Document":LLM_response["document"],
        "Page":LLM_response["page"]
    }
    answer = LLM_response
    return answer



if(__name__=="__main__"):
    llm_response = get_LLM_search_result("GAAP Q4 FY25 earning")
    print(llm_response)
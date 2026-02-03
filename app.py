from flask import Flask, request, jsonify
from flask_cors import CORS
from pathlib import Path
import os
from embedder import embed_data_in_db
from query_engine import get_LLM_search_result
import traceback

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = Path("data/documents")
COLLECTION_NAME = "pdf_rag"

@app.route('/upload', methods=['POST'])
def upload_file():
    try:
        # Check if file is present in request
        if 'file' not in request.files:
            return jsonify({
                "status": "error",
                "message": "No file provided in request"
            }), 400
        
        file = request.files['file']
        
        # Check if filename is empty
        if file.filename == '':
            return jsonify({
                "status": "error",
                "message": "No file selected"
            }), 400
        
        filepath = UPLOAD_FOLDER / file.filename
        file.save(filepath)
        
        # Process and embed the document into Weaviate
        embed_data_in_db(filepath, collection_name=COLLECTION_NAME)
        
        return jsonify({
            "status": "success",
            "message": f"Document '{file.filename}' processed and indexed successfully.",
            "filename": file.filename
        }), 200
        
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error in upload_file: {error_trace}")
        return jsonify({
            "status": "error",
            "message": f"Failed to process document: {str(e)}"
        }), 500


@app.route('/query', methods=['POST'])
def query_doc():
    """
    Query the document database.
    Expects JSON body with 'query' field.
    """
    try:
        # Get JSON data from request
        data = request.get_json()
        
        # Validate query parameter
        if not data or 'query' not in data:
            return jsonify({
                "status": "error",
                "message": "No query provided in request body"
            }), 400
        
        query = data['query']
        
        if not query or not query.strip():
            return jsonify({
                "status": "error",
                "message": "Query cannot be empty"
            }), 400
        
        # Get answer from LLM with RAG
        answer_data = get_LLM_search_result(query)
        
        return jsonify({
            "status": "success",
            "query": query,
            "answer": answer_data["answer"],
            "citation": {
                "document": answer_data["document"],
                "page": answer_data["page"]
            }
        }), 200
        
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"Error in query_doc: {error_trace}")
        return jsonify({
            "status": "error",
            "message": f"Failed to process query: {str(e)}"
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "healthy",
        "message": "RAG API is running"
    }), 200


@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "message": "RAG Pipeline API",
        "endpoints": {
            "/upload": "POST - Upload and process documents",
            "/query": "POST - Query the document database",
            "/health": "GET - Health check"
        }
    }), 200


if __name__ == '__main__':
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    
    # Start the Flask app
    print(f"Starting RAG API server...")
    print(f"Upload folder: {UPLOAD_FOLDER.absolute()}")
    print(f"Collection name: {COLLECTION_NAME}")
    app.run(host='0.0.0.0', port=5000, debug=True)
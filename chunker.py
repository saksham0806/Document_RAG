import os
from pathlib import Path
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.pipeline_options import smolvlm_picture_description, EasyOcrOptions, PdfPipelineOptions, RapidOcrOptions
from docling.datamodel.base_models import InputFormat
from docling.chunking import HybridChunker
from docling.datamodel.pipeline_options import granite_picture_description

def convert_document(DOCUMENT_PATH):
    format_options = {
        InputFormat.PDF: PdfFormatOption(
            pipeline_options=PdfPipelineOptions(
                generate_page_images=True,
                extract_layout=True,
                extract_structure=True,
                do_ocr=True,
                do_picture_description=True,
                picture_description_options=smolvlm_picture_description,
                ocr_options=RapidOcrOptions(),
            )
        )
    }
    
    convertor = DocumentConverter(format_options=format_options)
    document = convertor.convert(DOCUMENT_PATH)
    parsed_document = document.document
    return parsed_document

def chunk_document(DOCUMENT_PATH):
    parsed_document = convert_document(DOCUMENT_PATH)
    chunker = HybridChunker()
    chunk_iter = chunker.chunk(dl_doc=parsed_document)
    
    chunks = []
    contexts = []
    sources = []
    
    for chunk in chunk_iter:
        chunks.append(chunk.text)
        context = chunker.contextualize(chunk=chunk)
        contexts.append(context)
        
        source_info = {
            'document_name': DOCUMENT_PATH.name
        }
        
        page_num = None
        line_num = None
        if hasattr(chunk, 'meta') and chunk.meta:
            if hasattr(chunk.meta, 'doc_items') and chunk.meta.doc_items:
                doc_item = chunk.meta.doc_items[0]
                if hasattr(doc_item, 'prov') and doc_item.prov:
                    for prov in doc_item.prov:
                        if hasattr(prov, 'page_no'):
                            page_num = prov.page_no
                            line_num = f"bbox: {prov.bbox}"
                            break
        
        if page_num is not None:
            source_info['page_number'] = page_num
        
        if line_num is not None:
            source_info['line_number'] = line_num
            
        sources.append(source_info)
    
    return chunks, contexts, sources

def check_chunks(DOCUMENT_PATH):
    chunks, contexts, sources = chunk_document(DOCUMENT_PATH)
    
    for i, (chunk, context, source) in enumerate(zip(chunks, contexts, sources)):
        print(f"CHUNK #{i+1}")
        print(f"\n--- Chunk Text ---")
        print(chunk)
        print(f"\n--- Context ---")
        print(context)
        print(f"\n--- Source Information ---")
        for key, value in source.items():
            print(f"{key}: {value}")
        
        print(f"\n{'='*60}\n")

if __name__ == "__main__":
    DOCUMENT_PATH = Path("./data/NVIDIAAn.pdf")
    check_chunks(DOCUMENT_PATH)
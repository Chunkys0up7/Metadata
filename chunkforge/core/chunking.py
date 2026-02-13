import hashlib
import uuid
from sentence_transformers import SentenceTransformer, util
import torch

# Load the model globally (lightweight version for chunking)
model = SentenceTransformer('all-MiniLM-L6-v2')

def get_paragraphs(text):
    """Splits text into paragraphs."""
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
    return paragraphs

def compute_similarity(text1, text2):
    """Computes cosine similarity between two pieces of text."""
    emb1 = model.encode(text1, convert_to_tensor=True)
    emb2 = model.encode(text2, convert_to_tensor=True)
    return util.cos_sim(emb1, emb2).item()

def semantic_chunking(text, similarity_threshold=0.5, max_chunk_size=1500, min_chunk_size=200):
    """
    Chunks text based on semantic similarity between paragraphs.
    
    Logic:
    1. Divide into paragraphs.
    2. Check similarity between consecutive paragraphs.
    3. Split if similarity < threshold or if chunk exceeds max_chunk_size.
    4. Merge if chunk < min_chunk_size (handled by not splitting).
    """
    paragraphs = get_paragraphs(text)
    if not paragraphs:
        return []

    chunks = []
    current_chunk_paragraphs = [paragraphs[0]]
    current_chunk_size = len(paragraphs[0])

    for i in range(1, len(paragraphs)):
        next_para = paragraphs[i]
        
        # Check similarity with the last paragraph in the current chunk
        similarity = compute_similarity(current_chunk_paragraphs[-1], next_para)
        
        # Decision logic
        should_split = False
        
        if similarity < similarity_threshold:
            should_split = True
        
        if current_chunk_size + len(next_para) > max_chunk_size:
            should_split = True
            
        # Don't split if current chunk is too small, unless the new para is also huge?
        # Actually min_chunk_size is more for merging at the end or avoiding tiny splits.
        
        if should_split and current_chunk_size >= min_chunk_size:
            chunks.append("\n\n".join(current_chunk_paragraphs))
            current_chunk_paragraphs = [next_para]
            current_chunk_size = len(next_para)
        else:
            current_chunk_paragraphs.append(next_para)
            current_chunk_size += len(next_para) + 2 # +2 for the double new line

    # Add the last chunk
    if current_chunk_paragraphs:
        chunks.append("\n\n".join(current_chunk_paragraphs))

    return chunks

def generate_chunk_metadata(doc_id, text, sequence_order, doc_slug):
    """Generates initial metadata for a chunk."""
    chunk_id = str(uuid.uuid4())
    content_hash = hashlib.sha256(text.encode('utf-8')).hexdigest()
    semantic_anchor = f"{doc_slug}.chunk-{sequence_order}"
    
    return {
        "id": chunk_id,
        "document_id": doc_id,
        "semantic_anchor": semantic_anchor,
        "content_hash": content_hash,
        "sequence_order": sequence_order,
        "text": text,
        "text_len": len(text)
    }

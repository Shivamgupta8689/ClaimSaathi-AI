import chromadb
from sentence_transformers import SentenceTransformer
from config import CHROMA_DIR

_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
_collection = _client.get_or_create_collection("policy_chunks")
_model = None

def _embedder():
    global _model
    if _model is None:
        _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _model

def chunk_text(text: str, size: int = 900, overlap: int = 120):
    clean = " ".join(text.split())
    if not clean:
        return []
    chunks, start = [], 0
    while start < len(clean):
        end = min(len(clean), start + size)
        chunks.append(clean[start:end])
        if end == len(clean):
            break
        start = max(end - overlap, start + 1)
    return chunks

def index_policy(doc_id: str, filename: str, text: str):
    chunks = chunk_text(text)
    if not chunks:
        return 0
    embeddings = _embedder().encode(chunks).tolist()
    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    _collection.upsert(ids=ids, documents=chunks,
                       metadatas=[{"doc_id": doc_id, "filename": filename, "chunk": i} for i in range(len(chunks))],
                       embeddings=embeddings)
    return len(chunks)

def retrieve(query: str, n: int = 5):
    if _collection.count() == 0:
        return []
    emb = _embedder().encode([query]).tolist()
    result = _collection.query(query_embeddings=emb, n_results=min(n, _collection.count()))
    rows = []
    for doc, meta, distance in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
        rows.append({"text": doc, "filename": meta.get("filename", "Policy document"),
                     "chunk": meta.get("chunk", 0), "distance": distance})
    return rows

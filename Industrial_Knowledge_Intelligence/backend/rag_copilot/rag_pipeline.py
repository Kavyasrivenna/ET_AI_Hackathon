import os
import json
import logging
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rag_pipeline")

# Try to import chromadb and sentence_transformers
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logger.warning("SentenceTransformers is not installed. Will use mock/fallback embeddings.")

try:
    import chromadb
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("ChromaDB is not installed. Will use local JSON-based vector store fallback.")

# Path for the JSON-based vector storage fallback
JSON_VECTOR_STORE_PATH = os.path.join(os.path.dirname(__file__), "../../database/vector_store.json")

class RAGPipeline:
    def __init__(self):
        self.model = None
        self.chroma_client = None
        self.collection = None
        self.use_fallback_store = True

        # Initialize Embedding Model
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                self.model = SentenceTransformer("all-MiniLM-L6-v2")
                logger.info("SentenceTransformer model loaded successfully.")
            except Exception as e:
                logger.error(f"Error loading SentenceTransformer: {str(e)}")
        
        # Initialize Vector Database
        if CHROMADB_AVAILABLE and self.model is not None:
            try:
                # Local persistent client
                db_path = os.path.join(os.path.dirname(__file__), "../../database/chroma_db")
                os.makedirs(db_path, exist_ok=True)
                self.chroma_client = chromadb.PersistentClient(path=db_path)
                self.collection = self.chroma_client.get_or_create_collection(
                    name="industrial_brain_kb"
                )
                self.use_fallback_store = False
                logger.info("ChromaDB database loaded successfully.")
            except Exception as e:
                logger.error(f"Failed to load ChromaDB, falling back: {str(e)}")
                self.use_fallback_store = True
        else:
            self.use_fallback_store = True

        if self.use_fallback_store:
            self._init_fallback_store()

    def _init_fallback_store(self):
        """Initializes local JSON vector database structure."""
        os.makedirs(os.path.dirname(JSON_VECTOR_STORE_PATH), exist_ok=True)
        if not os.path.exists(JSON_VECTOR_STORE_PATH):
            with open(JSON_VECTOR_STORE_PATH, "w") as f:
                json.dump([], f)
            logger.info("Initialized local JSON vector store at " + JSON_VECTOR_STORE_PATH)

    def _get_mock_embedding(self, text: str) -> list:
        """Generates a pseudo-deterministic vector for fallback embedding based on term frequencies."""
        # Standardize text
        words = re.findall(r'\w+', text.lower()) if 're' in globals() else text.lower().split()
        vector = np.zeros(384) # Match dimensions of all-MiniLM-L6-v2
        for idx, word in enumerate(words[:100]):
            char_sum = sum(ord(c) for c in word)
            vector[char_sum % 384] += 1.0
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        return vector.tolist()

    def chunk_text(self, text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> list:
        """Chunks a larger text document into smaller pieces with overlap."""
        if not text:
            return []
            
        words = text.split()
        chunks = []
        
        i = 0
        while i < len(words):
            chunk_words = words[i:i + chunk_size]
            chunk_text = " ".join(chunk_words)
            chunks.append(chunk_text)
            i += (chunk_size - chunk_overlap)
            
        return chunks

    def add_document(self, doc_id: str, text: str, metadata: dict = None):
        """Adds a document to the vector store by chunking and embedding."""
        if not text or len(text.strip()) == 0:
            return

        chunks = self.chunk_text(text)
        logger.info(f"Adding document {doc_id}: chunked into {len(chunks)} fragments.")

        for idx, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk_{idx}"
            chunk_metadata = metadata.copy() if metadata else {}
            chunk_metadata["source_doc"] = doc_id
            chunk_metadata["chunk_index"] = idx
            
            # Extract basic equipment IDs inside metadata for filtering
            import re
            eq_matches = list(set(re.findall(r'\b([P|M|B|V|C|T|E]-\d{3})\b', chunk, re.IGNORECASE)))
            if eq_matches:
                chunk_metadata["equipment_ids"] = ",".join(eq_matches)

            if not self.use_fallback_store:
                try:
                    # Embed using SentenceTransformers
                    embedding = self.model.encode(chunk).tolist()
                    self.collection.add(
                        documents=[chunk],
                        embeddings=[embedding],
                        metadatas=[chunk_metadata],
                        ids=[chunk_id]
                    )
                except Exception as e:
                    logger.error(f"Error saving to ChromaDB: {str(e)}, falling back to JSON.")
                    self._add_to_fallback(chunk_id, chunk, chunk_metadata)
            else:
                self._add_to_fallback(chunk_id, chunk, chunk_metadata)

    def _add_to_fallback(self, chunk_id: str, text: str, metadata: dict):
        """Saves a chunk to the fallback JSON store."""
        try:
            # Generate deterministic mock vector or sentence transformer vector
            if self.model is not None:
                embedding = self.model.encode(text).tolist()
            else:
                embedding = self._get_mock_embedding(text)
                
            with open(JSON_VECTOR_STORE_PATH, "r") as f:
                store = json.load(f)
                
            # Check if exists, update or append
            exists = False
            for item in store:
                if item["id"] == chunk_id:
                    item["text"] = text
                    item["metadata"] = metadata
                    item["embedding"] = embedding
                    exists = True
                    break
                    
            if not exists:
                store.append({
                    "id": chunk_id,
                    "text": text,
                    "metadata": metadata,
                    "embedding": embedding
                })
                
            with open(JSON_VECTOR_STORE_PATH, "w") as f:
                json.dump(store, f)
        except Exception as e:
            logger.error(f"Failed to add to fallback vector store: {str(e)}")

    def query(self, query_text: str, top_k: int = 3) -> list:
        """Queries the vector database for matching chunks."""
        if not self.use_fallback_store:
            try:
                query_embedding = self.model.encode(query_text).tolist()
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k
                )
                
                output = []
                if results and "documents" in results and results["documents"]:
                    for idx in range(len(results["documents"][0])):
                        output.append({
                            "id": results["ids"][0][idx],
                            "text": results["documents"][0][idx],
                            "metadata": results["metadatas"][0][idx],
                            "score": float(results["distances"][0][idx]) if "distances" in results else 0.0
                        })
                return output
            except Exception as e:
                logger.error(f"Error querying ChromaDB: {str(e)}, falling back to JSON.")

        # Fallback Vector Similarity Engine (Cosine Similarity)
        try:
            if not os.path.exists(JSON_VECTOR_STORE_PATH):
                return []
                
            with open(JSON_VECTOR_STORE_PATH, "r") as f:
                store = json.load(f)
                
            if not store:
                return []
                
            # Embed query
            if self.model is not None:
                query_embedding = self.model.encode(query_text)
            else:
                query_embedding = np.array(self._get_mock_embedding(query_text))
                
            scored_items = []
            for item in store:
                emb = np.array(item["embedding"])
                # Compute Cosine similarity
                dot = np.dot(query_embedding, emb)
                norm_q = np.linalg.norm(query_embedding)
                norm_e = np.linalg.norm(emb)
                sim = dot / (norm_q * norm_e) if norm_q > 0 and norm_e > 0 else 0.0
                scored_items.append((sim, item))
                
            # Sort by similarity descending
            scored_items.sort(key=lambda x: x[0], reverse=True)
            
            output = []
            for sim, item in scored_items[:top_k]:
                output.append({
                    "id": item["id"],
                    "text": item["text"],
                    "metadata": item["metadata"],
                    "score": round(float(sim), 4) # Higher is better in cosine similarity
                })
            return output
        except Exception as e:
            logger.error(f"Error in fallback query: {str(e)}")
            return []

if __name__ == "__main__":
    pipeline = RAGPipeline()
    pipeline.add_document("doc1", "Centrifugal Pump P-101 requires bearing checks every 3 months. Lubricate with Shell Gadus S2.", {"type": "manual"})
    pipeline.add_document("doc2", "Induction Motor M-205 exhibits critical safety protocols. Ensure LOTO is activated before working.", {"type": "sop"})
    res = pipeline.query("How to maintain Pump P-101?")
    print(json.dumps(res, indent=4))

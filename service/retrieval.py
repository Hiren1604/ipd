import numpy as np
import hnswlib
from rank_bm25 import BM25Okapi

# --- CONFIGURATION ---
DIMENSION = 8
K_NEIGHBORS = 5  # Number of results to retrieve from each source
ALPHA = 0.6      # Weight for Reciprocal Rank Fusion (0.0 to 1.0)
k_constant = 60  # RRF constant

# --- MOCK EMBEDDING FUNCTION ---
# In a real application, you would use a model like Sentence-Transformers here.
def get_embeddings(texts, dim):
    """Generates mock, deterministic embeddings for demonstration."""
    vectors = []
    for text in texts:
        # Simple hash-based vector generation ensures the same text yields the same vector
        # Note: This is NOT a real semantic embedding, just a placeholder.
        np.random.seed(hash(text) % (2**32 - 1))
        vectors.append(np.random.rand(dim))
    return np.float32(np.array(vectors))


def run_hybrid_search(corpus, query, keyword_query):
    print("\n" + "="*50)
    print(f"Starting Hybrid Search...")
    print(f"Corpus Size: {len(corpus)} documents")
    print(f"Query (Semantic): '{query}'")
    print(f"Query (Keyword): '{keyword_query}'")
    print("="*50)

    # --- 1. HNSW (DENSE/SEMANTIC) INDEXING ---
    print("1. Building HNSW Index (Semantic)...")
    doc_embeddings = get_embeddings(corpus, DIMENSION)
    query_embedding = get_embeddings([query], DIMENSION)

    # Initialize and build the HNSW index
    index = hnswlib.Index(space='cosine', dim=DIMENSION)
    index.init_index(max_elements=len(corpus), ef_construction=200, M=16)
    index.add_items(doc_embeddings, np.arange(len(corpus)))
    index.set_ef(50) # Set search quality

    # --- 2. BM25 (SPARSE/KEYWORD) INDEXING ---
    print("2. Building BM25 Index (Keyword)...")
    tokenized_corpus = [doc.lower().split(" ") for doc in corpus]
    bm25 = BM25Okapi(tokenized_corpus)
    tokenized_query = keyword_query.lower().split(" ")

    # --- 3. HYBRID SEARCH EXECUTION ---

    # A. HNSW Search (Semantic)
    hnsw_labels, hnsw_distances = index.knn_query(query_embedding, k=K_NEIGHBORS)
    hnsw_results = hnsw_labels[0]

    # B. BM25 Search (Keyword)
    bm25_scores = bm25.get_scores(tokenized_query)
    bm25_results = np.argsort(bm25_scores)[::-1][:K_NEIGHBORS]

    # --- 4. COMBINE AND RE-RANK using Reciprocal Rank Fusion (RRF) ---
    print("3. Combining ranks using RRF...")
    rrf_scores = {}

    def apply_rrf(results, weight):
        for rank, doc_index in enumerate(results):
            # RRF Formula: RRF_score = weight / (rank + 1 + k_constant)
            rrf_score = weight / (rank + 1 + k_constant)
            if doc_index not in rrf_scores:
                rrf_scores[doc_index] = 0.0
            rrf_scores[doc_index] += rrf_score

    # Apply RRF to HNSW results (weighted by ALPHA)
    apply_rrf(hnsw_results, ALPHA)
    # Apply RRF to BM25 results (weighted by 1 - ALPHA)
    apply_rrf(bm25_results, 1.0 - ALPHA)

    # Sort all unique documents by the combined RRF score
    final_ranked_docs = sorted(rrf_scores.items(), key=lambda item: item[1], reverse=True)

    # --- 5. DISPLAY RESULTS ---
    print("\n" + ">>> FINAL HYBRID SEARCH RESULTS <<<")
    for rank, (doc_index, rrf_score) in enumerate(final_ranked_docs):
        # Contextual scores retrieval
        bm25_score = bm25_scores[doc_index]
        
        # Get HNSW similarity (1 - distance) for context
        hnsw_distance = hnsw_distances[0][np.where(hnsw_labels[0] == doc_index)][0] if doc_index in hnsw_results else np.nan
        hnsw_similarity = 1 - hnsw_distance if not np.isnan(hnsw_distance) else 0.0

        print(f"\nRANK {rank + 1}: (ID {doc_index})")
        print(f"  RRF Score (Combined): {rrf_score:.6f}")
        print(f"  BM25 Score (Keyword): {bm25_score:.3f}")
        print(f"  HNSW Sim (Semantic): {hnsw_similarity:.3f}")
        print(f"  Document: {corpus[doc_index]}")

# --- USER INPUT SECTION ---

# Default Corpus: Feel free to modify this list
default_corpus = [
    "The planet Mars is red and cold, orbiting the sun, a beautiful red world.",
    "Jupiter is the largest planet in our solar system, known for its Great Red Spot and many moons.",
    "The quick brown fox jumps over the lazy dog.",
    "A lazy dog is no match for a quick fox, especially if it's a puppy.",
    "The red fox is a widespread species of medium-sized canine.",
]

# Default Query: You can change these two queries to test the hybrid effect!
default_query = "The biggest planet in space" # Semantic search
default_keyword_query = "red planet"           # Keyword search

# You can uncomment these lines to take live input in a script environment
# print("\n--- Enter Corpus (documents should be separated by a new line/comma/etc.) ---")
# corpus_input = input("Enter corpus documents: ")
# user_corpus = corpus_input.split('\n') # Adjust splitting based on how you enter documents

# print("\n--- Enter Queries ---")
# user_query = input("Enter Semantic Query: ")
# user_keyword_query = input("Enter Keyword Query (for BM25): ")

# Running with the default, pre-defined inputs for demonstration:
run_hybrid_search(default_corpus, default_query, default_keyword_query)
import os
import json
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance

# ==== Configuration ====
start_year = 1961
end_year = 1968  # inclusive
collection_name = "ipd_data_kk"

# ==== Connect to Qdrant (set global timeout here) ====
qdrant = QdrantClient(url="https://jasmine-snooty-alayna.ngrok-free.dev", timeout=120)

# ==== Check existing collections ====
collections = qdrant.get_collections().collections
existing_names = [c.name for c in collections]

# ==== Create collection if missing ====
if collection_name not in existing_names:
    print(f"📁 Creating new collection '{collection_name}' ...")

    # Try to find a sample file to determine vector size
    sample_year = None
    for y in range(start_year, end_year + 1):
        sample_path = f"data/{y}/embeddings_{y}.npy"
        if os.path.exists(sample_path):
            sample_year = y
            break

    if sample_year is None:
        raise FileNotFoundError(f"No embeddings found for any year between {start_year} and {end_year}.")

    sample_embeddings = np.load(f"data/{sample_year}/embeddings_{sample_year}.npy")
    vector_size = sample_embeddings.shape[1]

    qdrant.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
    )
else:
    print(f"✅ Using existing collection '{collection_name}'")

# ==== Get current count ====
count = qdrant.count(collection_name).count or 0
print(f"📊 Existing points in collection: {count}")

# ==== Process each year ====
for year in range(start_year, end_year + 1):
    data_dir = f"data/{year}"
    embeddings_path = os.path.join(data_dir, f"embeddings_{year}.npy")
    chunks_path = os.path.join(data_dir, f"chunks_{year}.json")

    if not (os.path.exists(embeddings_path) and os.path.exists(chunks_path)):
        print(f"⚠️ Skipping {year} — missing files.")
        continue

    embeddings = np.load(embeddings_path)
    with open(chunks_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    if len(embeddings) != len(chunks):
        print(f"⚠️ Skipping {year} — mismatched embeddings/chunks count.")
        continue

    print(f"🚀 Uploading {len(chunks)} vectors for {year} ...")

    # ---- Prepare all points ----
    points = [
        PointStruct(
            id=int(count + i),
            vector=embeddings[i].tolist(),
            payload={"year": year, "chunk": chunks[i]},
        )
        for i in range(len(chunks))
    ]

    # ---- Upload in batches ----
    batch_size = 500
    for i in range(0, len(points), batch_size):
        batch = points[i : i + batch_size]
        qdrant.upsert(
            collection_name=collection_name,
            points=batch,
            wait=True,
        )

    count += len(points)
    print(f"✅ Added {len(points)} embeddings for year {year} (total ~{count})")

print(f"🎉 Done! Uploaded all data for years {start_year}–{end_year} into '{collection_name}'.")

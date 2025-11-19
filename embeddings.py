from google.colab import drive
drive.mount('/content/drive')
# Check GPU
!nvidia-smi
# Install dependencies
!pip install -q torch sentence-transformers tiktoken
import torch
from sentence_transformers import SentenceTransformer

device = "cuda" if torch.cuda.is_available() else "cpu"
print("Using device:", device)

# ✅ Allow custom code to load the Nomic model
model = SentenceTransformer(
    "nomic-ai/nomic-embed-text-v1",
    device=device,
    trust_remote_code=True
)
import tiktoken

def chunk_text(text, chunk_size=512, overlap=50):
    """
    Split text into overlapping chunks using GPT-3 tokenizer.
    chunk_size: number of tokens per chunk
    overlap: number of tokens that overlap between chunks
    """
    tokenizer = tiktoken.get_encoding("cl100k_base")
    tokens = tokenizer.encode(text)
    chunks = []
    start = 0

    while start < len(tokens):
        end = min(start + chunk_size, len(tokens))
        chunk = tokenizer.decode(tokens[start:end])
        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks
    import os
import numpy as np
import json
from google.colab import files
import shutil

# ===============================
# ✂️ TEXT CHUNKING FUNCTION
# ===============================
def chunk_text(text, chunk_size=512, overlap=50):
    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap

    return chunks


# ===============================
# ⚙️ CONFIGURATION
# ===============================
start_year = 1980
end_year   = 1987

base_input_path = "/content/drive/MyDrive/MARKDOWN IPD"
base_output_path = "/content/embeddings"

os.makedirs(base_output_path, exist_ok=True)

# ===============================
# 🚀 MAIN LOOP
# ===============================
for year in range(start_year, end_year + 1):
    year = str(year)
    year_path = os.path.join(base_input_path, year)

    # Skip if this year folder does not exist
    if not os.path.exists(year_path):
        print(f"⚠️ Year folder not found: {year_path} — skipping.")
        continue

    texts, file_names = [], []

    # 1️⃣ Load markdown files from month subfolders
    for month_folder in os.listdir(year_path):
        month_path = os.path.join(year_path, month_folder)

        if not os.path.isdir(month_path):
            continue

        for fname in os.listdir(month_path):
            if fname.endswith(".md"):
                full_path = os.path.join(month_path, fname)
                with open(full_path, "r", encoding="utf-8") as f:
                    text = f.read().strip()
                    if text:
                        texts.append(text)
                        file_names.append(f"{year}/{month_folder}/{fname}")

    if not texts:
        print(f"⚠️ No markdown files found for {year}, skipping.")
        continue

    print(f"✅ Loaded {len(texts)} markdown files for {year}")

    # 2️⃣ Chunking
    all_chunks = []
    chunk_sources = []

    for i, text in enumerate(texts):
        chunks = chunk_text(text, chunk_size=512, overlap=50)
        all_chunks.extend(chunks)
        chunk_sources.extend([file_names[i]] * len(chunks))

    print(f"✅ Total chunks created: {len(all_chunks)}")

    # 3️⃣ Generate embeddings
    embeddings = model.encode(
        all_chunks,
        convert_to_tensor=True,
        show_progress_bar=True
    )

    print(f"✅ Embeddings generated for {year}, shape: {embeddings.shape}")

    # 4️⃣ Save results inside the year's folder
    year_output_dir = os.path.join(base_output_path, year)
    os.makedirs(year_output_dir, exist_ok=True)

    emb_path = os.path.join(year_output_dir, f"embeddings_{year}.npy")
    chunk_path = os.path.join(year_output_dir, f"chunks_{year}.json")

    np.save(emb_path, embeddings.cpu().numpy())

    with open(chunk_path, "w", encoding="utf-8") as f:
        json.dump(
            [{"file": src, "text": chunk} for src, chunk in zip(chunk_sources, all_chunks)],
            f,
            ensure_ascii=False,
            indent=2
        )

    print(f"💾 Saved: {emb_path}")
    print(f"💾 Saved: {chunk_path}")

    # 5️⃣ Zip and download this year's embeddings immediately
    year_zip_path = f"/content/embeddings_{year}.zip"
    shutil.make_archive(year_zip_path.replace(".zip", ""), "zip", year_output_dir)

    print(f"📦 Downloading embeddings for {year}...")
    files.download(year_zip_path)

    # Clean up the zip file after download
    os.remove(year_zip_path)
    print(f"🎉 Year {year} complete and downloaded!\n")


# ===============================
# 📦 Final zip of all years
# ===============================
zip_path = "/content/embeddings_all_years.zip"
shutil.make_archive(zip_path.replace(".zip", ""), "zip", base_output_path)
files.download(zip_path)

print("🎉 All done! Complete archive downloaded.")
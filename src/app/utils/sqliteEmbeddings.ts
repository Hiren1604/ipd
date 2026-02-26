// NOTE:
// The original implementation used native sqlite3, which fails to build on
// some serverless platforms (e.g. Vercel) due to node-gyp / distutils issues.
// To keep deployment simple, these functions are now lightweight no-ops / stubs.
// They preserve the existing API so the rest of the app code does not break,
// but they do not actually persist embeddings.

export async function initDatabase() {
  // no-op
  return;
}

export async function removeEmbedding(filename: string) {
  console.warn(
    `[sqliteEmbeddings] removeEmbedding called for "${filename}", but sqlite-based storage is disabled in this build.`
  );
}

export async function storeEmbedding(text: string, id: string) {
  console.warn(
    `[sqliteEmbeddings] storeEmbedding called for id "${id}", but sqlite-based storage is disabled in this build.`
  );
}

export async function similaritySearch(_query: string, _topK = 3) {
  console.warn(
    "[sqliteEmbeddings] similaritySearch called, but sqlite-based storage is disabled in this build."
  );
  return [];
}

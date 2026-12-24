"""向量库：Chroma 持久化目录 chroma_db，collection=git_corpus（cosine）。"""

import chromadb
from langchain_chroma import Chroma

from config import CHROMA_DIR, COLLECTION_NAME

BATCH_SIZE = 64


def build_store(chunks, embeddings) -> int:
    """写入向量库并返回条数；已有同名集合时清空重建。"""
    if not chunks:
        raise RuntimeError("没有可入库的块")
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    names = [getattr(c, "name", c) for c in client.list_collections()]
    if COLLECTION_NAME in names:
        old_count = client.get_collection(COLLECTION_NAME).count()
        client.delete_collection(COLLECTION_NAME)
        print(f"检测到旧库 {old_count} 条，已清空重建")

    vector_store = Chroma(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        collection_metadata={"hnsw:space": "cosine"},
    )
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        vector_store.add_documents(batch, ids=[c.id for c in batch])

    count = client.get_collection(COLLECTION_NAME).count()
    if count != len(chunks):
        raise RuntimeError(f"入库条数不一致: {count} != {len(chunks)}")
    return count
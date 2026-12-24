"""检索：加载已持久化的 chroma_db，向量检索并按 record_id 去重取前 k 个不同来源。"""

import sys
from functools import lru_cache

import chromadb
from langchain_chroma import Chroma

from config import CHROMA_DIR, COLLECTION_NAME, TOP_K
from embeddings import get_embeddings

CANDIDATE_K = 45  # 去重前的初筛候选数（5 * 9）


@lru_cache(maxsize=1)
def get_store(embeddings=None) -> Chroma:
    """连接已持久化的向量库（不重新建库）。"""
    if not CHROMA_DIR.exists():
        raise FileNotFoundError(f"向量库不存在: {CHROMA_DIR}，请先运行 python src/main.py build")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        client.get_collection(COLLECTION_NAME)
    except Exception as e:
        raise RuntimeError(f"集合 {COLLECTION_NAME} 不存在，请先运行 python src/main.py build") from e
    return Chroma(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings or get_embeddings(),
    )


def search(
    query: str,
    k: int = TOP_K,
    store: Chroma | None = None,
    kind: str | None = None,
    *,
    dedupe: bool = True,
    candidate_k: int = CANDIDATE_K,
) -> list[dict]:
    """向量检索，按距离升序返回前 k 条。

    默认（改进策略）：先取 candidate_k 个候选，按 record_id 去重后返回前 k 个不同来源。
    dedupe=False（基线对照用）：直接取向量最近的 k 个块，同一来源的多个块会重复出现。
    kind 不为空时按语料类型（manual / issue）过滤；kind=None 表示不过滤。
    """
    store = store or get_store()
    pool_k = candidate_k if dedupe else k
    candidates = store.similarity_search_with_score(
        query, k=pool_k, filter={"kind": kind} if kind else None
    )
    hits, seen = [], set()
    for doc, distance in candidates:
        record_id = doc.metadata["record_id"]
        if dedupe:
            if record_id in seen:
                continue
            seen.add(record_id)
        hits.append(
            {
                "record_id": record_id,
                "chunk_id": getattr(doc, "id", None) or doc.metadata.get("chunk_id", ""),
                "kind": doc.metadata["kind"],
                "title": doc.metadata["title"],
                "source": doc.metadata["source"],
                "location": doc.metadata["location"],
                "distance": round(float(distance), 4),
                "text": doc.page_content,
            }
        )
        if len(hits) == k:
            break
    if not hits:
        raise RuntimeError("检索结果为空")
    return hits


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "git status 显示文件被修改，git diff 为空，CRLF 换行符"
    print(f"query: {q}    top{TOP_K}:")
    for i, h in enumerate(search(q), 1):
        print(f"[{i}] {h['record_id']}  {h['kind']}  d={h['distance']}  | {h['location']} | {h['title']}")
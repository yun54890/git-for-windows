"""本地 BGE 嵌入：LangChain HuggingFaceEmbeddings 封装。"""

import math

from langchain_huggingface import HuggingFaceEmbeddings

from config import MODEL_DIR

EMBED_DIM = 512


def get_embeddings() -> HuggingFaceEmbeddings:
    """加载仓库内离线 BGE 模型（512 维，向量已归一化）。"""
    if not MODEL_DIR.is_dir():
        raise FileNotFoundError(f"嵌入模型目录不存在: {MODEL_DIR}")
    return HuggingFaceEmbeddings(
        model_name=str(MODEL_DIR),
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def _cosine(a, b) -> float:
    # 向量已归一化，点积即余弦
    return sum(x * y for x, y in zip(a, b))


if __name__ == "__main__":
    emb = get_embeddings()
    text = "git 换行符导致文件全部显示已修改"
    v = emb.embed_query(text)
    if len(v) != EMBED_DIM:
        raise RuntimeError(f"向量维度 {len(v)} != {EMBED_DIM}")
    print(f"维度: {len(v)}，模长: {math.sqrt(sum(x * x for x in v)):.4f}")

    q1 = emb.embed_query("CRLF 换行符导致 git 显示文件被修改")
    q2 = emb.embed_query("core.autocrlf 设置问题，git diff 为空")
    q3 = emb.embed_query("火锅底料怎么做")
    print(f"相似句余弦: {_cosine(v, q1):.3f}")
    print(f"相关句余弦: {_cosine(v, q2):.3f}")
    print(f"无关句余弦: {_cosine(v, q3):.3f}")
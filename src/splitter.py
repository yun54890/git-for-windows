"""文本分块：RecursiveCharacterTextSplitter 切成子块 Document。"""

from collections import Counter

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import CHUNK_OVERLAP, CHUNK_SIZE
from loader import load_documents

SEPARATORS = ["\n\n", "\n", "。", "！", "？", "；", ". ", " ", ""]


def split_documents(docs, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=SEPARATORS,
        add_start_index=True,
    )
    chunks = []
    for doc in docs:
        title = doc.metadata["title"]
        pieces = splitter.split_documents([doc])
        for i, piece in enumerate(pieces, 1):
            meta = dict(piece.metadata)
            meta["chunk_index"] = i
            chunks.append(
                Document(
                    id=f"{doc.id}#{i:04d}",
                    page_content=f"{title}\n{piece.page_content.strip()}",
                    metadata=meta,
                )
            )
    if not chunks:
        raise RuntimeError("分块结果为空")
    return chunks


if __name__ == "__main__":
    docs = load_documents()
    chunks = split_documents(docs)
    kinds = Counter(c.metadata["kind"] for c in chunks)
    lengths = [len(c.page_content) for c in chunks]
    print(f"文档数: {len(docs)} -> 块数: {len(chunks)} {dict(kinds)}")
    print(f"块长 min={min(lengths)} max={max(lengths)}")
    print("示例:", chunks[0].id, chunks[0].metadata.get("start_index"), "|", chunks[0].page_content[:60].replace("\n", " "))
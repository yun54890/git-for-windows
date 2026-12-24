"""语料加载：data/*.jsonl -> LangChain Document（一条记录一个 Document）。"""

import json
from collections import Counter

from langchain_core.documents import Document

from config import ISSUES_PATH, MANUALS_PATH


def load_documents(paths=(MANUALS_PATH, ISSUES_PATH)):
    docs = []
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(f"语料不存在: {path}")
        with open(path, encoding="utf-8-sig") as f:
            for lineno, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as e:
                    raise ValueError(f"{path.name} 第 {lineno} 行 JSON 解析失败: {e}") from e
                docs.append(
                    Document(
                        id=row["id"],
                        page_content=row["text"].strip(),
                        metadata={
                            "record_id": row["id"],
                            "kind": row["kind"],
                            "title": row["title"],
                            "source": row["source"],
                            "location": row["location"],
                        },
                    )
                )
    if not docs:
        raise RuntimeError("语料为空")
    return docs


if __name__ == "__main__":
    docs = load_documents()
    print(f"文档数: {len(docs)}", dict(Counter(d.metadata["kind"] for d in docs)))
    print("示例:", docs[0].id, "|", docs[0].metadata["title"])
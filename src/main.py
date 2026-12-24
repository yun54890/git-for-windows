"""命令行入口：python src/main.py build

第一层异常在模块内抛出，这里统一收口成阶段报告 + 退出码（0 成功 / 1 失败）。
运行日志写入 output/logs/build.log。
"""

import argparse
import sys
import time
from collections import Counter

from config import CHROMA_DIR, COLLECTION_NAME, LOG_DIR, ROOT
from embeddings import get_embeddings
from loader import load_documents
from splitter import split_documents
from store import build_store


def _load(state: dict) -> str:
    docs = load_documents()
    state["docs"] = docs
    kinds = Counter(d.metadata["kind"] for d in docs)
    return f"{len(docs)} 条（manual {kinds.get('manual', 0)} / issue {kinds.get('issue', 0)}）"


def _split(state: dict) -> str:
    chunks = split_documents(state["docs"])
    state["chunks"] = chunks
    kinds = Counter(c.metadata["kind"] for c in chunks)
    return f"{len(chunks)} 块（manual {kinds.get('manual', 0)} / issue {kinds.get('issue', 0)}）"


def _index(state: dict) -> str:
    count = build_store(state["chunks"], get_embeddings())
    return f"count={count}，collection={COLLECTION_NAME}，目录={CHROMA_DIR.name}"


def build() -> bool:
    started = time.time()
    state: dict = {}
    lines: list[str] = []

    def emit(text: str) -> None:
        print(text)
        lines.append(text)

    emit(f"# build 开始 {time.strftime('%Y-%m-%d %H:%M:%S')}")
    stages = [
        ("读取语料", _load),
        ("分块", _split),
        ("嵌入并入库", _index),
    ]
    ok = True
    for i, (name, fn) in enumerate(stages, 1):
        t = time.time()
        try:
            detail = fn(state)
            emit(f"[{i}/{len(stages)}] {name:<8} OK    {detail}  ({time.time() - t:.1f}s)")
        except Exception as e:
            emit(f"[{i}/{len(stages)}] {name:<8} FAIL  {type(e).__name__}: {e}")
            emit(f"结果: 失败（第 {i} 步）")
            ok = False
            break
    if ok:
        emit(f"结果: 成功  用时 {time.time() - started:.1f}s")
    emit(f"# build 结束 {time.strftime('%Y-%m-%d %H:%M:%S')}")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / "build.log"
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"日志: {log_path.relative_to(ROOT)}")
    return ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Git 换行符故障查证助手")
    parser.add_argument("command", choices=["build"], help="build=读取语料、分块、嵌入并写入向量库")
    args = parser.parse_args()
    if args.command == "build":
        sys.exit(0 if build() else 1)


if __name__ == "__main__":
    main()
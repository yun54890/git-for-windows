"""检索对照：14 题 -> 基线（原问向量检索） vs 改进（kind 过滤 + 候选 45 + 去重） -> top5 / Hit@5。

固定条件：同一份向量库（chroma_db，collection=git_corpus）、同一嵌入模型、同一题集、top_k=5。

策略口径：
- baseline   原问向量检索：原问原样编码，直接取向量最近的 5 个块；不按 kind 过滤、不去重。
- dedupe_only 消融：原问 + 候选 45 + 按 record_id 去重（不过滤 kind）。
- kind_only  消融：原问 + 按题面 kind 过滤（top5，不扩池、不去重）。
- improved   当前线上策略：按题面 kind 过滤 + 候选 45 + 按 record_id 去重。

输出（均在 output/logs/）：
- eval_report.json   当前线上策略（improved）逐题明细，结构与旧报告兼容
- eval_compare.json  两套主策略 + 消融的完整明细、汇总、逐题变化
- eval_compare.md    可直接贴进答题纸 / 说明书的对照表

用法：
    python src/evaluate.py               # 全量对照（含消融）
    python src/evaluate.py --no-ablation # 只跑 baseline 与 improved
"""

import argparse
import json
import time

from config import (
    CHROMA_DIR,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    COLLECTION_NAME,
    EVAL_QUESTIONS_PATH,
    LOG_DIR,
    MODEL_DIR,
    ROOT,
    TOP_K,
)
from retriever import CANDIDATE_K, get_store, search

STRATEGIES = {
    "baseline": {
        "label": "原问向量检索（top5，不按 kind 过滤、不去重）",
        "kind_filter": False,
        "dedupe": False,
        "candidate_k": TOP_K,
    },
    "dedupe_only": {
        "label": "原问 + 候选 45 + 按 record_id 去重",
        "kind_filter": False,
        "dedupe": True,
        "candidate_k": CANDIDATE_K,
    },
    "kind_only": {
        "label": "原问 + 按题面 kind 过滤（top5，不扩池、不去重）",
        "kind_filter": True,
        "dedupe": False,
        "candidate_k": TOP_K,
    },
    "improved": {
        "label": "改进策略（按题面 kind 过滤 + 候选 45 + 按 record_id 去重）",
        "kind_filter": True,
        "dedupe": True,
        "candidate_k": CANDIDATE_K,
    },
}
MAIN_PAIR = ("baseline", "improved")
ABLATION = ("kind_only", "dedupe_only")


def _run_one(item: dict, store, spec: dict) -> dict:
    """按一套策略检索一道题，返回 top5 与命中判定。"""
    started = time.perf_counter()
    hits = search(
        item["question"],
        k=TOP_K,
        store=store,
        kind=item["kind"] if spec["kind_filter"] else None,
        dedupe=spec["dedupe"],
        candidate_k=spec["candidate_k"],
    )
    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    ids = {h["record_id"] for h in hits}
    matched = [bool(ids & set(group)) for group in item["evidence_groups"]]
    return {
        "query": item["question"],
        "kind_filter": item["kind"] if spec["kind_filter"] else None,
        "candidate_k": spec["candidate_k"],
        "dedupe": spec["dedupe"],
        "hit_at_5": any(matched),
        "all_evidence_at_5": all(matched),
        "matched_groups": matched,
        "distinct_records": len(ids),
        "elapsed_ms": elapsed_ms,
        "top5": [
            {
                "rank": i,
                "record_id": h["record_id"],
                "chunk_id": h["chunk_id"],
                "kind": h["kind"],
                "title": h["title"],
                "source": h["source"],
                "location": h["location"],
                "distance": h["distance"],
            }
            for i, h in enumerate(hits, 1)
        ],
    }


def _summary(rows: list[dict]) -> dict:
    n = len(rows)
    times = [r["elapsed_ms"] for r in rows]
    hits = sum(r["hit_at_5"] for r in rows)
    return {
        "questions": n,
        "hit_at_5": hits,
        "hit_at_5_rate": round(hits / n, 4) if n else 0.0,
        "all_evidence_at_5": sum(r["all_evidence_at_5"] for r in rows),
        "avg_ms": round(sum(times) / n, 1) if n else 0.0,
        "max_ms": max(times) if times else 0.0,
    }


def _change(base_row: dict, imp_row: dict) -> str:
    if imp_row["hit_at_5"] and not base_row["hit_at_5"]:
        return "miss→hit"
    if base_row["hit_at_5"] and not imp_row["hit_at_5"]:
        return "hit→miss"
    return "保持命中" if imp_row["hit_at_5"] else "保持未命中"


def _ids(row: dict) -> str:
    return "、".join(f"{h['record_id']}({h['distance']})" for h in row["top5"])


def evaluate(ablation: bool = True) -> dict:
    questions = json.loads(EVAL_QUESTIONS_PATH.read_text(encoding="utf-8-sig"))
    if not questions:
        raise RuntimeError("eval_questions.json 为空")
    store = get_store()

    # 预热：首次检索会加载 BGE 模型并建立 HNSW 连接，不计入单题耗时
    t0 = time.perf_counter()
    search("warm up", k=1, store=store)
    warmup_ms = round((time.perf_counter() - t0) * 1000, 1)

    names = [*MAIN_PAIR, *(ABLATION if ablation else ())]
    results: dict[str, list[dict]] = {name: [] for name in names}
    for item in questions:
        for name in names:
            row = {
                "id": item["id"],
                "kind": item["kind"],
                "evidence_groups": item["evidence_groups"],
                **_run_one(item, store, STRATEGIES[name]),
            }
            results[name].append(row)

    rows = []
    for idx, item in enumerate(questions):
        base_row, imp_row = results["baseline"][idx], results["improved"][idx]
        rows.append(
            {
                "id": item["id"],
                "kind": item["kind"],
                "question": item["question"],
                "evidence_groups": item["evidence_groups"],
                "change": _change(base_row, imp_row),
                "baseline_top5": [h["record_id"] for h in base_row["top5"]],
                "improved_top5": [h["record_id"] for h in imp_row["top5"]],
                "baseline": base_row,
                "improved": imp_row,
                "ablation": {name: results[name][idx] for name in names if name in ABLATION},
            }
        )

    meta = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "collection": COLLECTION_NAME,
        "chunks_in_store": store._collection.count(),
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "embedding_model": str(MODEL_DIR.relative_to(ROOT)) if MODEL_DIR.is_relative_to(ROOT) else str(MODEL_DIR),
        "vector_store_dir": str(CHROMA_DIR.relative_to(ROOT)) if CHROMA_DIR.is_relative_to(ROOT) else str(CHROMA_DIR),
        "top_k": TOP_K,
        "candidate_k": CANDIDATE_K,
        "warmup_ms": warmup_ms,
        "questions": len(questions),
    }
    summaries = {
        name: {"label": STRATEGIES[name]["label"], "params": {k: v for k, v in STRATEGIES[name].items() if k != "label"}, **_summary(results[name])}
        for name in names
    }
    return {"meta": meta, "summaries": summaries, "rows": rows, "results": results, "strategies": STRATEGIES, "names": names}


def _write_markdown(compare: dict, path) -> None:
    meta, summaries, rows = compare["meta"], compare["summaries"], compare["rows"]
    lines = [
        "# 检索对照（Hit@5）",
        "",
        f"- 生成时间：{meta['generated_at']}",
        f"- 语料快照：{meta['chunks_in_store']} 块（collection `{meta['collection']}`，chunk_size={meta['chunk_size']}，chunk_overlap={meta['chunk_overlap']}）",
        f"- 嵌入模型：`{meta['embedding_model']}`；top_k={meta['top_k']}，候选池={meta['candidate_k']}",
        f"- 计时口径：每题只计一次检索耗时（ms），模型/索引预热 {meta['warmup_ms']} ms 不计入",
        "",
        "## 策略汇总",
        "",
        "| 策略 | 说明 | Hit@5 | Hit@5 率 | 全证据覆盖 | 平均耗时 ms | 最大耗时 ms |",
        "|---|---|---|---|---|---|---|",
    ]
    for name in compare["names"]:
        s = summaries[name]
        lines.append(
            f"| {name} | {s['label']} | {s['hit_at_5']}/{s['questions']} | {s['hit_at_5_rate']:.1%} | "
            f"{s['all_evidence_at_5']}/{s['questions']} | {s['avg_ms']} | {s['max_ms']} |"
        )
    lines += [
        "",
        "## 逐题对照：baseline（原问向量检索） vs improved（当前线上策略）",
        "",
        "| 题号 | kind | 基线 | 改进 | 变化 | 基线 top5（record_id(distance)） | 改进 top5（record_id(distance)） | 基线 ms | 改进 ms |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        b, i = r["baseline"], r["improved"]
        mark = lambda v: "HIT" if v else "MISS"
        lines.append(
            f"| {r['id']} | {r['kind']} | {mark(b['hit_at_5'])} | {mark(i['hit_at_5'])} | {r['change']} | "
            f"{_ids(b)} | {_ids(i)} | {b['elapsed_ms']} | {i['elapsed_ms']} |"
        )
    if any(r["ablation"] for r in rows):
        lines += [
            "",
            "## 消融：每项改动各自的贡献",
            "",
            "| 题号 | baseline | kind_only | dedupe_only | improved |",
            "|---|---|---|---|---|",
        ]
        for r in rows:
            mark = lambda v: "HIT" if v else "MISS"
            cells = [mark(r["baseline"]["hit_at_5"])]
            for name in ("kind_only", "dedupe_only"):
                ab = r["ablation"].get(name)
                cells.append(f"{mark(ab['hit_at_5'])}（{','.join(h['record_id'] for h in ab['top5'])}）" if ab else "-")
            cells.append(mark(r["improved"]["hit_at_5"]))
            lines.append(f"| {r['id']} | " + " | ".join(cells) + " |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="检索对照：baseline vs improved")
    parser.add_argument("--no-ablation", action="store_true", help="只跑 baseline 与 improved，不跑消融")
    args = parser.parse_args()

    compare = evaluate(ablation=not args.no_ablation)
    meta, summaries, rows = compare["meta"], compare["summaries"], compare["rows"]

    print(f"语料快照: {meta['chunks_in_store']} 块  collection={meta['collection']}  warmup={meta['warmup_ms']}ms")
    print("\n策略汇总:")
    for name in compare["names"]:
        s = summaries[name]
        print(
            f"  {name:<12} Hit@5={s['hit_at_5']}/{s['questions']} ({s['hit_at_5_rate']:.1%})  "
            f"全证据={s['all_evidence_at_5']}/{s['questions']}  平均 {s['avg_ms']}ms  {s['label']}"
        )
    print("\n逐题对照 (baseline -> improved):")
    for r in rows:
        b, i = r["baseline"], r["improved"]
        mark = lambda v: "HIT " if v else "MISS"
        print(f"  {r['id']} {r['kind']:<6} {mark(b['hit_at_5'])} -> {mark(i['hit_at_5'])}  {r['change']:<5} | 基线: {_ids(b)}")
        if r["change"] in ("miss→hit", "hit→miss"):
            print(f"  {'':<4} {'':<6} {'':<12}        | 改进: {_ids(i)}")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "strategy": "improved",
        "meta": meta,
        "label": summaries["improved"]["label"],
        **summaries["improved"],
        "rows": compare["results"]["improved"],
    }
    (LOG_DIR / "eval_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    out_compare = {
        "meta": meta,
        "strategies": summaries,
        "rows": rows,
    }
    (LOG_DIR / "eval_compare.json").write_text(json.dumps(out_compare, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(
        {"meta": meta, "summaries": summaries, "rows": rows, "names": compare["names"]},
        LOG_DIR / "eval_compare.md",
    )
    print("\n报告:")
    for name in ("eval_report.json", "eval_compare.json", "eval_compare.md"):
        print(" ", (LOG_DIR / name).relative_to(ROOT))


if __name__ == "__main__":
    main()
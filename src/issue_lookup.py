"""第三题取证：按主案例现象检索历史 Issue，输出前 5 个不同候选与最相关 Issue 详情。

直接调用 Agent 的 find_cases / get_issue 工具（与线上模型看到的返回一致），
再补充原始记录里的报告版本、状态、回复数等字段。

用法：
    python src/issue_lookup.py                 # 默认用主案例现象查询
    python src/issue_lookup.py "查询词"

输出（output/logs/）：
    issue_candidates.json   查询词、前五候选、最相关 Issue 的工具返回与原始字段
    issue_candidates.md     可直接贴进答题纸的候选表与详情摘录
"""

import json
import sys
import time

from agent import _issues, find_cases, get_issue
from config import LOG_DIR, ROOT
from retriever import get_store, search

DEFAULT_QUERY = (
    "git status shows modified files, git diff empty, git add nothing to commit, "
    "phantom modification, .gitattributes text=auto eol=lf, Windows, CRLF"
)


def lookup(query: str = DEFAULT_QUERY) -> dict:
    query = query.strip()
    if not query:
        raise ValueError("查询词不能为空")
    # 预热：首次检索会加载 BGE 模型，不计入工具耗时
    search("warm up", k=1, store=get_store())
    started = time.perf_counter()
    candidates = json.loads(find_cases.invoke({"query": query}))
    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)

    issues = _issues()
    enriched = []
    for rank, item in enumerate(candidates, 1):
        row = issues.get(item["id"], {})
        meta = row.get("metadata") or {}
        enriched.append(
            {
                "rank": rank,
                **item,
                "source": row.get("source"),
                "reported_version": row.get("reported_version"),
                "reported_os": row.get("reported_os"),
                "state": meta.get("state"),
                "created": meta.get("created"),
                "comments": meta.get("comments"),
                "notes_count": len(row.get("notes") or []),
            }
        )

    top = enriched[0]
    detail = json.loads(get_issue.invoke({"issue_number": top["issue_number"]}))
    raw = issues.get(top["id"], {})
    return {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "query": query,
        "tool": "find_cases(query) -> 5 条候选；get_issue(issue_number) -> 详情",
        "elapsed_ms": elapsed_ms,
        "candidates": enriched,
        "top_issue": {
            "issue_number": top["issue_number"],
            "tool_return": detail,
            "raw_notes": raw.get("notes") or [],
        },
    }


def _write_markdown(result: dict, path) -> None:
    lines = [
        "# 第三题（1）从现象检索历史 Issue",
        "",
        f"- 生成时间：{result['generated_at']}",
        f"- 查询词：`{result['query']}`",
        f"- 工具：{result['tool']}（find_cases 耗时 {result['elapsed_ms']} ms）",
        "",
        "## 前五个不同候选（find_cases 原始返回）",
        "",
        "| 排名 | Issue | 标题 | 位置 | 距离 | 报告版本 | 状态 | 评论/附回复 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in result["candidates"]:
        lines.append(
            f"| {c['rank']} | [#{c['issue_number']}]({c['source']}) | {c['title']} | {c['location']} | "
            f"{c['distance']} | {c.get('reported_version') or '-'} | {c.get('state') or '-'} | "
            f"{c.get('comments')}/{c.get('notes_count')} |"
        )
    top = result["top_issue"]
    t = top["tool_return"]
    meta = t.get("metadata") or {}
    lines += [
        "",
        f"## 最相关 Issue：#{top['issue_number']}",
        "",
        f"- 标题：{t.get('title')}",
        f"- 链接：{t.get('source')}",
        f"- 位置：{t.get('location')}",
        f"- 报告版本：{t.get('reported_version')}；报告系统：{t.get('reported_os')}",
        f"- 状态：{meta.get('state')}；创建：{meta.get('created')}；评论：{meta.get('comments')}；快照：{meta.get('snapshot')}",
        "",
        "### 正文摘录（get_issue 返回的 excerpt）",
        "",
        "```text",
        (t.get("excerpt") or "").strip(),
        "```",
        "",
        "### 维护者 / 后续回复（notes）",
        "",
    ]
    notes = top.get("raw_notes") or []
    if not notes:
        lines.append("（该工单在离线快照中没有附回复）")
    for i, note in enumerate(notes, 1):
        lines += [
            f"**回复 {i}** — {note.get('author')}，{note.get('created')}，{note.get('source')}",
            "",
            "```text",
            (note.get("text") or "").strip(),
            "```",
            "",
        ]
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    query = " ".join(sys.argv[1:]).strip() or DEFAULT_QUERY
    result = lookup(query)
    print(f"query: {result['query']}")
    print("前五候选:")
    for c in result["candidates"]:
        print(f"  [{c['rank']}] {c['id']}  d={c['distance']}  {c.get('state')}  {c.get('reported_version')}  | {c['title']}")
    top = result["top_issue"]["tool_return"]
    print(f"\n最相关 Issue: #{top['id'].split(':')[1]}  {top['title']}")
    print(f"  报告环境: {top.get('reported_version')} / {top.get('reported_os')}")
    print(f"  状态: {top.get('metadata')}")
    print(f"  回复数: {len(result['top_issue']['raw_notes'])}")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    out_json = LOG_DIR / "issue_candidates.json"
    out_md = LOG_DIR / "issue_candidates.md"
    out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(result, out_md)
    print("\n报告:")
    for p in (out_json, out_md):
        print(" ", p.relative_to(ROOT))


if __name__ == "__main__":
    main()
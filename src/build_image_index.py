"""一次性脚本：从原始 Git 手册生成 章节 -> 配图 映射，并把配图复制到 frontend/images。

用法（在仓库根目录）：
    python src/build_image_index.py
    python src/build_image_index.py --src "D:\\...\\01_Git官方手册中文版"

产出：
    data/manual_images.json    {"manual:08.2": [{"file": "smudge.png", "caption": "..."}, ...]}
    frontend/images/*.png      前端可静态托管的配图
"""

import argparse
import json
import re
import shutil
from pathlib import Path

from config import DATA_DIR, MANUALS_PATH, ROOT

DEFAULT_SRC = Path(
    r"C:\Users\Administrator\Downloads\自选项目RAG_学生包_V4.0\04_四项目知识库资料\01_Git官方手册中文版"
)
OUT_JSON = DATA_DIR / "manual_images.json"
OUT_DIR = ROOT / "frontend" / "images"
# 文件名前缀 -> 章节号："02.2_..." -> "2.2"；"A1_3..." -> "A1.3"
MD_SECTION_RE = re.compile(r"^(?:(\d+)\.(\d+)_|([A-Z])(\d+)_(\d+))")
# manual title 前缀 -> 章节号："2.2 Git 基础" / "A1.3 附录 A"
TITLE_SECTION_RE = re.compile(r"^(?:(\d+)\.(\d+)|([A-Z])(\d+)\.(\d+))\s")
IMG_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


def _md_section(filename: str) -> str:
    m = MD_SECTION_RE.match(filename)
    if not m:
        return ""
    a, b, letter, n, k = m.groups()
    return f"{int(a)}.{int(b)}" if a else f"{letter}{int(n)}.{int(k)}"


def _title_section(title: str) -> str:
    m = TITLE_SECTION_RE.match(title)
    if not m:
        return ""
    a, b, letter, n, k = m.groups()
    return f"{int(a)}.{int(b)}" if a else f"{letter}{int(n)}.{int(k)}"


def build(src: Path) -> dict:
    md_dir, img_dir = src / "01_章节文本", src / "02_配图"
    if not md_dir.is_dir() or not img_dir.is_dir():
        raise FileNotFoundError(f"找不到 01_章节文本 / 02_配图：{src}")

    section_to_id = {}
    with open(MANUALS_PATH, encoding="utf-8-sig") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            sec = _title_section(row.get("title", ""))
            if sec:
                section_to_id[sec] = row["id"]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.iterdir():
        if old.is_file():
            old.unlink()  # 清掉上一轮生成的旧图，避免残留

    mapping, copied = {}, 0
    for md in sorted(md_dir.glob("*.md")):
        record_id = section_to_id.get(_md_section(md.name), "")
        if not record_id:
            print(f"跳过（对不上 manual id）: {md.name}")
            continue
        figures = []
        for caption, target in IMG_RE.findall(md.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://")):
                continue
            file = Path(target).name
            src_img = img_dir / file
            if not src_img.exists():
                print(f"缺失配图: {md.name} -> {file}")
                continue
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_img, OUT_DIR / file)
            copied += 1
            figures.append({"file": file, "caption": caption.strip()})
        if figures:
            mapping[record_id] = figures

    OUT_JSON.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"mapping": mapping, "copied": copied}


def main() -> None:
    parser = argparse.ArgumentParser(description="生成 Git 手册章节 -> 配图映射")
    parser.add_argument("--src", default=str(DEFAULT_SRC), help="原始 Git 手册目录（含 01_章节文本 / 02_配图）")
    args = parser.parse_args()

    result = build(Path(args.src))
    mapping, copied = result["mapping"], result["copied"]
    total = sum(len(v) for v in mapping.values())
    top = sorted(((len(v), k) for k, v in mapping.items()), reverse=True)[:3]
    print(f"章节映射: {len(mapping)} 章 / {total} 张图（复制 {copied} 次到 {OUT_DIR.relative_to(ROOT)}）")
    print(f"映射文件: {OUT_JSON.relative_to(ROOT)}")
    print("配图最多的章节:", ", ".join(f"{k}={n}张" for n, k in top))


if __name__ == "__main__":
    main()
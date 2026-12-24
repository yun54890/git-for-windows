"""项目配置：路径与参数的唯一来源。"""

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")  # 不覆盖已有的环境变量

# 离线运行（须早于导入 transformers / chromadb）
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

# 语料
DATA_DIR = ROOT / "data"
MANUALS_PATH = DATA_DIR / "manuals.jsonl"
ISSUES_PATH = DATA_DIR / "issues.jsonl"
MANUAL_IMAGES_PATH = DATA_DIR / "manual_images.json"  # 章节配图映射（由 build_image_index.py 生成）
EVAL_QUESTIONS_PATH = ROOT / "eval_questions.json"

# 离线嵌入模型（默认仓库内 models/bge-small-zh-v1.5）
MODEL_DIR = Path(os.environ.get("RAG_BGE_MODEL_DIR") or ROOT / "models" / "bge-small-zh-v1.5")

# 向量库（Chroma 持久化目录）
CHROMA_DIR = Path(os.environ.get("RAG_CHROMA_DIR") or ROOT / "chroma_db")
COLLECTION_NAME = "git_corpus"

# 模型服务（OpenAI 兼容）
API_BASE = os.environ.get("RAG_API_BASE", "http://127.0.0.1:8081/v1")
MODEL_NAME = os.environ.get("RAG_MODEL", "qwen3.5:9b")

# 分块与检索
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 180
TOP_K = 5

# 输出目录：运行日志、两轮对话记录、截图与演示视频等统一放这里
OUTPUT_DIR = ROOT / "output"
LOG_DIR = OUTPUT_DIR / "logs"
QA_DIR = OUTPUT_DIR / "qa"
SHOTS_DIR = OUTPUT_DIR / "screenshots"
VIDEO_DIR = OUTPUT_DIR / "videos"
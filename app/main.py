"""FastAPI 入口：提供 /api/ask、/api/health，并托管 frontend/ 静态页面。"""

import json
import sys
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import agent  # noqa: E402
from config import API_BASE, CHROMA_DIR, COLLECTION_NAME, LOG_DIR, MODEL_NAME  # noqa: E402

FRONTEND_DIR = ROOT / "frontend"
IMAGES_DIR = FRONTEND_DIR / "images"
FRONTEND_DIR.mkdir(parents=True, exist_ok=True)
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Git 换行符故障查证助手", version="1.0.0")
_AGENT_LOCK = threading.Lock()  # 本机 CPU/内存有限，同时只跑一个问答
_LOG_LOCK = threading.Lock()


def _append_api_log(record: dict) -> None:
    """每次 /api/ask 追加一行 JSON 到 output/logs/api_requests.jsonl（失败不影响接口）。"""
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with _LOG_LOCK, open(LOG_DIR / "api_requests.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        pass


class AskRequest(BaseModel):
    question: str
    # [{"role": "user" / "assistant", "content": "..."}]
    history: list[dict] = Field(default_factory=list)


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "model": MODEL_NAME,
        "api_base": API_BASE,
        "collection": COLLECTION_NAME,
        "chroma_exists": CHROMA_DIR.exists(),
        "images": len(list(IMAGES_DIR.glob("*"))) if IMAGES_DIR.exists() else 0,
    }


@app.post("/api/ask")
def ask(req: AskRequest) -> dict:
    question = (req.question or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="question 不能为空")
    try:
        with _AGENT_LOCK:
            report = agent.answer(question, req.history)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent 执行失败: {e}") from e

    # finish_reason=direct、没有来源、且答复在反问 → 模型在向用户补充信息
    asks = "？" in report["answer"] or "?" in report["answer"]
    awaiting_info = report["finish_reason"] == "direct" and not report["sources"] and asks
    result = {**report, "awaiting_info": awaiting_info}
    _append_api_log({"time": time.strftime("%Y-%m-%d %H:%M:%S"), **result})
    return result


# 静态资源放在最后挂载，避免吞掉前面注册的 /api 路由
app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
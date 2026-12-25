"""Qwen3.5 聊天模型：OpenAI 兼容接口（默认 http://127.0.0.1:8081/v1，qwen3.5:9b）。"""

from langchain_openai import ChatOpenAI

from config import API_BASE, MODEL_NAME


def get_llm(**kwargs) -> ChatOpenAI:
    """返回 ChatOpenAI 客户端。

    - temperature=0：回答尽量稳定
    - reasoning_effort="none"：关闭 qwen3.5 的思考过程（服务端是 Ollama，
      默认会把 max_tokens 全花在 reasoning 上，content 为空还慢；关掉后 2 字约 1.6s）
    """
    params = dict(
        base_url=API_BASE,
        api_key="not-needed",
        model=MODEL_NAME,
        temperature=0,
        timeout=300,
        extra_body={"reasoning_effort": "none"},
    )
    params.update(kwargs)
    return ChatOpenAI(**params)


if __name__ == "__main__":

    llm = get_llm(streaming=True)
    print("流式回复: \n", end="", flush=True)
    n = 0
    for chunk in llm.stream("用一句话说明 Git 中 core.autocrlf 的作用"):
        if chunk.content:
            print(chunk.content, end="", flush=True)
            n += 1
"""Gemini adapter with a narrow interface for the agent graph."""
import json
from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings


class GeminiService:
    """Creates Gemini LangChain clients and validates JSON-shaped model outputs."""

    def __init__(self, api_key: str, model: str, embedding_model: str) -> None:
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY must be configured before using the agent.")
        self.chat = ChatGoogleGenerativeAI(model=model, google_api_key=api_key, temperature=0)
        self.embeddings = GoogleGenerativeAIEmbeddings(model=embedding_model, google_api_key=api_key)

    def json_response(self, prompt: str) -> dict[str, Any]:
        """Invoke Gemini and parse a JSON object, stripping a markdown fence if necessary."""
        raw = self.chat.invoke(prompt).content
        if isinstance(raw, list):
            raw = "".join(str(part) for part in raw)
        text = str(raw).strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return json.loads(text)

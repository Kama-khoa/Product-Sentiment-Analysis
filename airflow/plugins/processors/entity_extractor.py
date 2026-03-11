import json
import time
from typing import Any, Dict, List

import google.generativeai as genai

from utils.logger import get_logger

logger = get_logger(__name__)

_ASPECT_CATEGORIES = ["Pin", "Camera", "Màn hình", "Hiệu năng", "Thiết kế", "Giá"]

_FEW_SHOT_EXAMPLES = """
Input: "pin trâu thật sự, dùng cả ngày không lo hết pin"
Output: {"entity": "unknown", "aspect_l1": "Pin", "segment": "pin trâu thật sự", "confidence": 0.95}

Input: "camera chụp đêm của Samsung S24 rất ấn tượng"
Output: {"entity": "Samsung S24", "aspect_l1": "Camera", "segment": "camera chụp đêm rất ấn tượng", "confidence": 0.92}

Input: "giá hơi cao so với tầm tiền"
Output: {"entity": "unknown", "aspect_l1": "Giá", "segment": "giá hơi cao so với tầm tiền", "confidence": 0.88}
"""

_SYSTEM_PROMPT = f"""You are a Vietnamese product review analyzer.
Extract entity, aspect category, and key segment from each comment.
Valid aspect categories: {_ASPECT_CATEGORIES}
Return only valid JSON. No explanation.

Examples:
{_FEW_SHOT_EXAMPLES}
"""


class EntityExtractor:

    _BATCH_SIZE = 50
    _REQUEST_DELAY_SECONDS = 1.0
    _MODEL_NAME = "gemini-1.5-flash"

    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(
            model_name=self._MODEL_NAME,
            system_instruction=_SYSTEM_PROMPT,
        )

    def extract_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        results = []
        for i in range(0, len(texts), self._BATCH_SIZE):
            batch = texts[i : i + self._BATCH_SIZE]
            batch_results = self._call_gemini_batch(batch)
            results.extend(batch_results)
            time.sleep(self._REQUEST_DELAY_SECONDS)
        return results

    def extract_single(self, text: str) -> Dict[str, Any]:
        results = self._call_gemini_batch([text])
        return results[0] if results else self._fallback_result(text)

    def _call_gemini_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        numbered = "\n".join(f"{i+1}. {t}" for i, t in enumerate(texts))
        prompt = f"Analyze each comment and return a JSON array of results:\n{numbered}"
        try:
            response = self._model.generate_content(prompt)
            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            parsed = json.loads(raw_text)
            if isinstance(parsed, list):
                return parsed
            return [parsed]
        except Exception as e:
            logger.warning("Gemini batch extraction failed: %s", e)
            return [self._fallback_result(t) for t in texts]

    @staticmethod
    def _fallback_result(text: str) -> Dict[str, Any]:
        return {
            "entity": "unknown",
            "aspect_l1": "unknown",
            "segment": text[:200],
            "confidence": 0.0,
        }

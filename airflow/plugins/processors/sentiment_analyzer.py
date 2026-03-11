from dataclasses import dataclass
from typing import Dict, List, Optional

from utils.logger import get_logger

logger = get_logger(__name__)

_CONFIDENCE_THRESHOLD = 0.80
_LABEL_MAP = {0: "NEGATIVE", 1: "NEUTRAL", 2: "POSITIVE"}


@dataclass
class SentimentResult:
    label: str
    score: float
    confidence: float
    inference_model: str


class PhoBERTSentimentAnalyzer:
    """
    Local PhoBERT fine-tuned sentiment classifier.
    Loaded once and reused across requests.
    Phase 3 implementation — requires fine-tuned checkpoint at model_path.
    """

    def __init__(self, model_path: str):
        self._model_path = model_path
        self._model = None
        self._tokenizer = None

    def load(self) -> None:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        from underthesea import word_tokenize

        self._tokenizer = AutoTokenizer.from_pretrained(self._model_path)
        self._model = AutoModelForSequenceClassification.from_pretrained(self._model_path)
        self._model.eval()
        self._word_tokenize = word_tokenize
        self._torch = torch
        logger.info("PhoBERT loaded from %s", self._model_path)

    def predict(self, text: str) -> SentimentResult:
        tokenized = self._word_tokenize(text, format="text")
        inputs = self._tokenizer(
            tokenized, return_tensors="pt", truncation=True, max_length=256
        )
        with self._torch.no_grad():
            logits = self._model(**inputs).logits
            probs = self._torch.softmax(logits, dim=-1)[0]
            confidence, pred_idx = self._torch.max(probs, dim=-1)

        return SentimentResult(
            label=_LABEL_MAP[pred_idx.item()],
            score=probs[2].item() - probs[0].item(),
            confidence=confidence.item(),
            inference_model="phobert",
        )

    def predict_batch(self, texts: List[str]) -> List[SentimentResult]:
        return [self.predict(t) for t in texts]


class GeminiFallbackAnalyzer:
    """
    Gemini-based sentiment classifier used when PhoBERT confidence <= threshold.
    """

    _MODEL_NAME = "gemini-1.5-flash"

    def __init__(self, api_key: str):
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(self._MODEL_NAME)

    def predict(self, text: str) -> SentimentResult:
        prompt = (
            f"Classify Vietnamese sentiment as POSITIVE, NEGATIVE, or NEUTRAL.\n"
            f"Return JSON only: {{\"label\": ..., \"score\": ...}}\n"
            f"Text: {text}"
        )
        try:
            response = self._model.generate_content(prompt)
            import json
            raw = response.text.strip().replace("```json", "").replace("```", "")
            parsed = json.loads(raw)
            return SentimentResult(
                label=parsed.get("label", "NEUTRAL"),
                score=float(parsed.get("score", 0.0)),
                confidence=1.0,
                inference_model="gemini",
            )
        except Exception as e:
            logger.warning("Gemini fallback failed: %s", e)
            return SentimentResult(label="NEUTRAL", score=0.0, confidence=0.0, inference_model="gemini_error")


class ConfidenceRoutingAnalyzer:
    """
    Routes sentiment analysis:
    - PhoBERT confidence > 0.80 → use PhoBERT result directly (~70-75% of cases)
    - PhoBERT confidence <= 0.80 → fallback to Gemini (~25-30% of cases)
    """

    def __init__(
        self,
        phobert: PhoBERTSentimentAnalyzer,
        gemini: GeminiFallbackAnalyzer,
        threshold: float = _CONFIDENCE_THRESHOLD,
    ):
        self._phobert = phobert
        self._gemini = gemini
        self._threshold = threshold

    def analyze(self, text: str) -> SentimentResult:
        result = self._phobert.predict(text)
        if result.confidence > self._threshold:
            return result
        logger.debug("Low confidence %.2f — routing to Gemini", result.confidence)
        return self._gemini.predict(text)

    def analyze_batch(self, texts: List[str]) -> List[SentimentResult]:
        return [self.analyze(t) for t in texts]

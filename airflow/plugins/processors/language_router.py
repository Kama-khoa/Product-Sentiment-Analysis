from enum import Enum
from typing import Tuple
from langdetect import detect, LangDetectException
import logging

logger = logging.getLogger(__name__)


class SupportedLanguage(str, Enum):
    VIETNAMESE = "vi"
    ENGLISH = "en"
    UNKNOWN = "unknown"


class LanguageRouter:

    MIN_TEXT_LENGTH = 5

    def detect(self, text: str) -> Tuple[SupportedLanguage, str]:
        if not text or len(text.strip()) < self.MIN_TEXT_LENGTH:
            return SupportedLanguage.UNKNOWN, "unknown"
        try:
            code = detect(text)
            if code == "vi":
                return SupportedLanguage.VIETNAMESE, "vi"
            if code == "en":
                return SupportedLanguage.ENGLISH, "en"
            return SupportedLanguage.ENGLISH, code
        except LangDetectException:
            return SupportedLanguage.UNKNOWN, "unknown"

    def route_to_model(self, text: str) -> Tuple[str, str]:
        lang, code = self.detect(text)
        if lang == SupportedLanguage.VIETNAMESE:
            return "phobert", code
        return "multilingual", code

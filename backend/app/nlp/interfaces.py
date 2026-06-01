from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol


MODEL_VERSION = "rule-based-v1"


@dataclass(frozen=True)
class ClassificationResult:
    label: str
    confidence: float
    explanation: str = ""
    model_version: str = MODEL_VERSION


@dataclass(frozen=True)
class GeoRelevanceResult:
    label: str
    score: float
    confidence: float
    explanation: str = ""
    model_version: str = MODEL_VERSION


@dataclass(frozen=True)
class CommentNlpResult:
    topic: ClassificationResult
    subtopic: ClassificationResult
    sentiment: ClassificationResult
    emotion: ClassificationResult
    stance: ClassificationResult
    locality: ClassificationResult
    geographic_relevance: GeoRelevanceResult
    is_spam: bool
    is_bot_like: bool
    toxicity_score: float
    intensity_score: float


class TopicClassifier(Protocol):
    def classify(self, text: str) -> ClassificationResult: ...


class SubtopicClassifier(Protocol):
    def classify(self, text: str, topic: str) -> ClassificationResult: ...


class SentimentClassifier(Protocol):
    def classify(self, text: str) -> ClassificationResult: ...


class EmotionClassifier(Protocol):
    def classify(self, text: str) -> ClassificationResult: ...


class StanceClassifier(Protocol):
    def classify(self, text: str, topic: str) -> ClassificationResult: ...


class LocalityDetector(Protocol):
    def classify(self, text: str) -> ClassificationResult: ...


class GeoRelevanceScorer(Protocol):
    def score(
        self,
        text: str,
        locality_detected: Optional[str],
        post_is_local: bool,
        source_is_local: bool,
        is_spam: bool,
    ) -> GeoRelevanceResult: ...


class SpamDetector(Protocol):
    def is_spam(self, text: str) -> ClassificationResult: ...

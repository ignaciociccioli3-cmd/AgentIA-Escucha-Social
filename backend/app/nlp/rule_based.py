from __future__ import annotations

import re
from collections import Counter
from typing import Optional

from app.nlp.interfaces import ClassificationResult, CommentNlpResult, GeoRelevanceResult, MODEL_VERSION
from app.normalization.text import normalize_for_matching


TOPIC_KEYWORDS: dict[str, list[str]] = {
    "Seguridad": [
        "robo",
        "robaron",
        "motochorro",
        "patrullaje",
        "policia",
        "inseguridad",
        "camara",
        "iluminacion",
        "droga",
        "violencia",
        "entradera",
    ],
    "Inflacion / precios": [
        "precio",
        "caro",
        "aumento",
        "tarifa",
        "alquiler",
        "super",
        "combustible",
        "sueldo",
        "inflacion",
    ],
    "Educacion": [
        "escuela",
        "docente",
        "paro",
        "vacante",
        "comedor",
        "aula",
        "jardin",
        "colegio",
    ],
    "Obra publica": [
        "bache",
        "asfalto",
        "vereda",
        "plaza",
        "luminaria",
        "obra",
        "calle rota",
        "zanja",
    ],
    "Transporte": [
        "colectivo",
        "tren",
        "sarmiento",
        "parada",
        "frecuencia",
        "boleto",
        "empresa",
        "transporte",
    ],
    "Salud": [
        "hospital",
        "salita",
        "turno",
        "ambulancia",
        "medicamento",
        "dengue",
        "guardia",
        "salud mental",
    ],
    "Servicios publicos": ["luz", "agua", "cloaca", "edenor", "corte", "recoleccion", "basura"],
    "Basura / recoleccion": ["basura", "recoleccion", "recolector", "contenedor", "residuos"],
    "Transito": ["transito", "semaforo", "choque", "embotellamiento", "multa", "estacionar"],
    "Politica municipal": ["intendente", "municipio", "campora", "concejal", "gestion", "municipal"],
    "Empleo": ["trabajo", "empleo", "changas", "desocupado", "busco laburo", "laburo"],
    "Vivienda": ["vivienda", "terreno", "lote", "alquiler", "casa", "toma"],
    "Comercio": ["comercio", "negocio", "local", "feria", "venta"],
    "Ambiente": ["arbol", "arroyo", "contaminacion", "humo", "basural", "ambiente"],
    "Cortes de luz": ["sin luz", "corte de luz", "edenor", "transformador", "baja tension"],
    "Agua / cloacas": ["sin agua", "cloaca", "agua", "pozo", "aysa", "inundado"],
    "Eventos / cultura": ["festival", "cultura", "evento", "recital", "plaza", "feria"],
}


SUBTOPIC_KEYWORDS: dict[str, dict[str, list[str]]] = {
    "Seguridad": {
        "Robos en via publica": ["robo", "robaron", "motochorro", "arrebato"],
        "Entraderas": ["entradera", "entraron a la casa"],
        "Falta de patrullaje": ["patrullaje", "patrullero", "policia", "presencia policial"],
        "Camaras de seguridad": ["camara", "monitoreo"],
        "Iluminacion": ["iluminacion", "oscuro", "luz de la calle"],
        "Inseguridad en paradas de colectivo": ["parada", "colectivo"],
        "Venta de drogas": ["droga", "transa"],
        "Violencia": ["violencia", "pelea", "golpe"],
    },
    "Inflacion / precios": {
        "Precio de alimentos": ["alimento", "super", "carne", "pan", "leche"],
        "Alquileres": ["alquiler", "inquilino"],
        "Tarifas": ["tarifa", "boleta", "luz", "gas", "agua"],
        "Transporte": ["boleto", "colectivo", "tren"],
        "Sueldos insuficientes": ["sueldo", "salario", "no alcanza"],
    },
    "Obra publica": {
        "Calles": ["calle"],
        "Baches": ["bache"],
        "Asfalto": ["asfalto"],
        "Veredas": ["vereda"],
        "Plazas": ["plaza"],
        "Luminarias": ["luminaria", "iluminacion"],
        "Obras inconclusas": ["inconclusa", "abandonada", "sin terminar"],
        "Reclamo por prioridades": ["prioridad", "propaganda"],
    },
    "Transporte": {
        "Colectivos": ["colectivo", "bondi"],
        "Tren Sarmiento": ["tren", "sarmiento"],
        "Frecuencias": ["frecuencia", "tarda", "demora"],
        "Paradas": ["parada"],
        "Aumentos": ["aumento", "boleto"],
        "Seguridad en transporte": ["robo", "inseguridad"],
    },
    "Salud": {
        "Hospitales": ["hospital"],
        "Salitas": ["salita"],
        "Turnos": ["turno"],
        "Ambulancias": ["ambulancia"],
        "Medicamentos": ["medicamento"],
        "Dengue": ["dengue", "mosquito"],
        "Salud mental": ["salud mental"],
    },
    "Educacion": {
        "Escuelas": ["escuela", "colegio"],
        "Infraestructura escolar": ["techo", "aula", "baño", "infraestructura"],
        "Docentes": ["docente", "maestra", "profesor"],
        "Paros": ["paro"],
        "Comedores": ["comedor"],
        "Seguridad escolar": ["robo", "seguridad"],
        "Vacantes": ["vacante", "inscripcion"],
    },
}


POSITIVE_WORDS = {
    "bien",
    "mejor",
    "gracias",
    "apoyo",
    "excelente",
    "bueno",
    "buenisimo",
    "buenísimo",
    "felicitaciones",
    "ojala",
    "esperanza",
    "mejoro",
    "mejoró",
    "solucionaron",
    "alegria",
    "alegría",
    "hermoso",
    "impecable",
    "valoro",
}
NEGATIVE_WORDS = {
    "mal",
    "malisimo",
    "malísimo",
    "harto",
    "miedo",
    "bronca",
    "desastre",
    "vergüenza",
    "verguenza",
    "nunca",
    "reclamo",
    "peligro",
    "abandono",
    "robaron",
    "roban",
    "robo",
    "caro",
    "aumento",
    "inflacion",
    "no funciona",
    "cortaron",
    "corrupcion",
    "corrupción",
    "mentira",
    "inutiles",
    "inútiles",
    "no alcanza",
}
TOXIC_WORDS = {"chorros", "inutiles", "ladrones", "corruptos", "basura", "mierda"}
SPAM_WORDS = {
    "sorteo",
    "ganaste",
    "gana",
    "ganá",
    "promo",
    "promocion",
    "seguidores",
    "seguime",
    "prestamo",
    "trabaja desde casa",
    "click",
    "whatsapp",
    "oferta imperdible",
}
OTHER_LOCATION_PATTERNS = [
    "soy de salta",
    "aca en cordoba",
    "en cordoba",
    "en caba",
    "capital federal",
    "soy de rosario",
    "aca en salta",
]
LOCAL_PHRASES = ["vivo aca", "en mi barrio", "aca en", "en merlo", "soy de merlo", "mi cuadra"]


class RuleBasedTopicClassifier:
    def classify(self, text: str) -> ClassificationResult:
        normalized = normalize_for_matching(text)
        scores = {
            topic: sum(1 for keyword in keywords if keyword in normalized)
            for topic, keywords in TOPIC_KEYWORDS.items()
        }
        topic, score = max(scores.items(), key=lambda item: item[1])
        if score <= 0:
            return ClassificationResult("Otros", 0.45, "No topic keyword matched.")
        confidence = min(0.95, 0.52 + score * 0.12)
        return ClassificationResult(topic, confidence, f"Matched {score} topic keyword(s).")


class RuleBasedSubtopicClassifier:
    def classify(self, text: str, topic: str) -> ClassificationResult:
        normalized = normalize_for_matching(text)
        subtopics = SUBTOPIC_KEYWORDS.get(topic, {})
        if not subtopics:
            return ClassificationResult("General", 0.45, "No configured subtopics for topic.")

        scores = {
            subtopic: sum(1 for keyword in keywords if keyword in normalized)
            for subtopic, keywords in subtopics.items()
        }
        subtopic, score = max(scores.items(), key=lambda item: item[1])
        if score <= 0:
            return ClassificationResult("General", 0.48, "No subtopic keyword matched.")
        return ClassificationResult(subtopic, min(0.93, 0.55 + score * 0.12), "Rule keyword match.")


class RuleBasedSentimentClassifier:
    def classify(self, text: str) -> ClassificationResult:
        normalized = normalize_for_matching(text)
        positive = sum(1 for word in POSITIVE_WORDS if word in normalized)
        negative = sum(1 for word in NEGATIVE_WORDS if word in normalized)
        if negative > positive:
            return ClassificationResult("Negativo", min(0.94, 0.58 + 0.1 * negative), "Negative terms.")
        if positive > negative:
            return ClassificationResult("Positivo", min(0.9, 0.58 + 0.1 * positive), "Positive terms.")
        return ClassificationResult("Neutral", 0.58, "Balanced or weak sentiment terms.")


class RuleBasedEmotionClassifier:
    def classify(self, text: str) -> ClassificationResult:
        normalized = normalize_for_matching(text)
        emotion_keywords = {
            "Enojo": ["bronca", "harto", "vergüenza", "verguenza", "desastre"],
            "Miedo": ["miedo", "peligro", "inseguridad", "robo", "robaron"],
            "Apoyo": ["apoyo", "bien", "gracias", "excelente"],
            "Burla": ["jaja", "ja ja", "circo"],
            "Tristeza": ["triste", "lamentable", "pena"],
            "Esperanza": ["ojala", "esperanza", "mejorar"],
            "Preocupacion": ["preocupa", "preocupacion", "urgente", "dengue", "corte"],
            "Desconfianza": ["propaganda", "mentira", "corrupto", "no les creo"],
        }
        scores = {
            emotion: sum(1 for keyword in keywords if keyword in normalized)
            for emotion, keywords in emotion_keywords.items()
        }
        emotion, score = max(scores.items(), key=lambda item: item[1])
        if score <= 0:
            return ClassificationResult("Preocupacion", 0.5, "Default civic-conversation emotion.")
        return ClassificationResult(emotion, min(0.92, 0.55 + 0.12 * score), "Rule keyword match.")


class RuleBasedStanceClassifier:
    def classify(self, text: str, topic: str) -> ClassificationResult:
        normalized = normalize_for_matching(text)
        stance_rules = [
            ("Pide mas patrullaje", ["patrullaje", "policia", "patrullero"]),
            ("Reclama mejor iluminacion", ["iluminacion", "oscuro", "luminaria"]),
            ("Reclama arreglo de calles", ["bache", "asfalto", "calle rota", "vereda"]),
            ("Reclama mas frecuencia de transporte", ["frecuencia", "tarda", "demora"]),
            ("Pide turnos o mejor atencion", ["turno", "guardia", "salita", "hospital"]),
            ("Cuestiona prioridades municipales", ["propaganda", "prioridad", "municipio"]),
            ("Valora una mejora local", ["gracias", "bien", "mejor", "excelente"]),
        ]
        for label, keywords in stance_rules:
            if any(keyword in normalized for keyword in keywords):
                return ClassificationResult(label, 0.76, f"Matched stance for {topic}.")
        if "?" in text:
            return ClassificationResult("Pide informacion", 0.6, "Question mark detected.")
        return ClassificationResult("Expresa reclamo u opinion general", 0.5, "Fallback stance.")


class RuleBasedLocalityDetector:
    def __init__(self, localities: dict[str, list[str]]):
        self.localities = localities
        self.terms = sorted(
            [
                (locality, term)
                for locality, aliases in localities.items()
                for term in [locality, *aliases]
            ],
            key=lambda item: len(item[1]),
            reverse=True,
        )

    def classify(self, text: str) -> ClassificationResult:
        normalized = normalize_for_matching(text)
        for locality, term in self.terms:
            normalized_term = normalize_for_matching(term)
            if re.search(rf"\b{re.escape(normalized_term)}\b", normalized):
                return ClassificationResult(locality, 0.9, f"Matched locality alias '{term}'.")
        return ClassificationResult("unknown", 0.35, "No locality mention.")


class RuleBasedGeoRelevanceScorer:
    def score(
        self,
        text: str,
        locality_detected: Optional[str],
        post_is_local: bool,
        source_is_local: bool,
        is_spam: bool,
    ) -> GeoRelevanceResult:
        normalized = normalize_for_matching(text)
        if is_spam:
            return GeoRelevanceResult("Descartable", 0.0, 0.95, "Spam or promotional content.")
        if any(pattern in normalized for pattern in OTHER_LOCATION_PATTERNS):
            return GeoRelevanceResult("Baja", 0.18, 0.88, "Explicitly references another locality.")
        if locality_detected and locality_detected != "unknown":
            return GeoRelevanceResult("Alta", 0.92, 0.9, "Mentions a configured locality.")
        if any(phrase in normalized for phrase in LOCAL_PHRASES) and source_is_local:
            return GeoRelevanceResult("Alta", 0.84, 0.78, "Uses local self-location phrase.")
        if source_is_local and post_is_local:
            return GeoRelevanceResult("Media", 0.64, 0.72, "Local source and local post context.")
        if any(term in normalized for term in ["pais", "nacional", "presidente", "argentina"]):
            return GeoRelevanceResult("Baja", 0.28, 0.65, "Generic or national topic.")
        return GeoRelevanceResult("Media", 0.5, 0.5, "Weak local evidence from source context.")


class RuleBasedSpamDetector:
    def is_spam(self, text: str) -> ClassificationResult:
        normalized = normalize_for_matching(text)
        if not normalized:
            return ClassificationResult("spam", 0.98, "Empty comment.")
        if normalized in {".", "jaja", "jeje", "😂", "🤣"}:
            return ClassificationResult("spam", 0.86, "Very short non-analytic content.")
        if re.search(r"https?://|www\\.", normalized):
            return ClassificationResult("spam", 0.8, "Contains outbound link.")
        if any(word in normalized for word in SPAM_WORDS):
            return ClassificationResult("spam", 0.9, "Promotional keyword.")
        if re.fullmatch(r"([a-z0-9])\1{4,}", normalized):
            return ClassificationResult("spam", 0.82, "Repeated character content.")
        words = normalized.split()
        if len(words) <= 3 and any(word in TOXIC_WORDS for word in words):
            return ClassificationResult("spam", 0.72, "Insult without analyzable content.")
        return ClassificationResult("not_spam", 0.82, "No spam rule matched.")


class RuleBasedSocialListeningPipeline:
    def __init__(self, localities: dict[str, list[str]]):
        self.topic_classifier = RuleBasedTopicClassifier()
        self.subtopic_classifier = RuleBasedSubtopicClassifier()
        self.sentiment_classifier = RuleBasedSentimentClassifier()
        self.emotion_classifier = RuleBasedEmotionClassifier()
        self.stance_classifier = RuleBasedStanceClassifier()
        self.locality_detector = RuleBasedLocalityDetector(localities)
        self.geo_scorer = RuleBasedGeoRelevanceScorer()
        self.spam_detector = RuleBasedSpamDetector()

    def classify_comment(
        self, text: str, post_text: str = "", source_is_local: bool = True
    ) -> CommentNlpResult:
        spam = self.spam_detector.is_spam(text)
        topic = self.topic_classifier.classify(f"{post_text} {text}")
        subtopic = self.subtopic_classifier.classify(f"{post_text} {text}", topic.label)
        sentiment = self.sentiment_classifier.classify(text)
        emotion = self.emotion_classifier.classify(text)
        stance = self.stance_classifier.classify(text, topic.label)
        locality = self.locality_detector.classify(text)
        post_locality = self.locality_detector.classify(post_text)
        post_is_local = post_locality.label != "unknown"
        geo = self.geo_scorer.score(
            text=text,
            locality_detected=locality.label,
            post_is_local=post_is_local,
            source_is_local=source_is_local,
            is_spam=spam.label == "spam",
        )
        return CommentNlpResult(
            topic=topic,
            subtopic=subtopic,
            sentiment=sentiment,
            emotion=emotion,
            stance=stance,
            locality=locality,
            geographic_relevance=geo,
            is_spam=spam.label == "spam",
            is_bot_like=spam.label == "spam" and spam.confidence >= 0.88,
            toxicity_score=self._toxicity_score(text),
            intensity_score=self._intensity_score(text),
        )

    def classify_post_topic(self, text: str) -> ClassificationResult:
        return self.topic_classifier.classify(text)

    def _toxicity_score(self, text: str) -> float:
        normalized = normalize_for_matching(text)
        matches = sum(1 for word in TOXIC_WORDS if word in normalized)
        return min(1.0, matches * 0.28)

    def _intensity_score(self, text: str) -> float:
        normalized = normalize_for_matching(text)
        markers = ["!!!", "urgente", "harto", "miedo", "no se puede", "desastre", "basta"]
        score = sum(0.18 for marker in markers if marker in normalized)
        if sum(1 for char in text if char.isupper()) > 12:
            score += 0.15
        if "!" in text:
            score += 0.12
        return min(1.0, score)


def top_labels(values: list[str], limit: int = 5) -> list[str]:
    return [label for label, _ in Counter(values).most_common(limit)]

from app.nlp.rule_based import RuleBasedSocialListeningPipeline


LOCALITIES = {
    "San Antonio de Padua": ["Padua", "estacion padua"],
    "Libertad": ["Libertad"],
    "Merlo Centro": ["centro de merlo"],
    "Merlo": ["Merlo"],
}


def test_rule_based_pipeline_classifies_local_security_comment() -> None:
    pipeline = RuleBasedSocialListeningPipeline(LOCALITIES)

    result = pipeline.classify_comment(
        "Vivo en Padua y da miedo, hace falta mas patrullaje en la parada.",
        post_text="Robo cerca de la estacion de Padua.",
    )

    assert result.topic.label == "Seguridad"
    assert result.subtopic.label in {"Robos en via publica", "Falta de patrullaje"}
    assert result.sentiment.label == "Negativo"
    assert result.emotion.label in {"Miedo", "Preocupacion"}
    assert result.locality.label == "San Antonio de Padua"
    assert result.geographic_relevance.label == "Alta"
    assert result.is_spam is False


def test_spam_comment_is_discardable() -> None:
    pipeline = RuleBasedSocialListeningPipeline(LOCALITIES)

    result = pipeline.classify_comment("SORTEO gana un celular manda WhatsApp al 11 2345 6789")

    assert result.is_spam is True
    assert result.is_bot_like is True
    assert result.geographic_relevance.label == "Descartable"


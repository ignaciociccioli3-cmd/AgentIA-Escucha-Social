from app.nlp.rule_based import RuleBasedGeoRelevanceScorer


def test_geo_relevance_low_for_explicit_other_location() -> None:
    scorer = RuleBasedGeoRelevanceScorer()

    result = scorer.score(
        text="Soy de Salta y pasa igual, es un problema nacional.",
        locality_detected=None,
        post_is_local=True,
        source_is_local=True,
        is_spam=False,
    )

    assert result.label == "Baja"
    assert result.score < 0.3


def test_geo_relevance_medium_from_local_context_only() -> None:
    scorer = RuleBasedGeoRelevanceScorer()

    result = scorer.score(
        text="El colectivo tarda mucho y nadie responde.",
        locality_detected=None,
        post_is_local=True,
        source_is_local=True,
        is_spam=False,
    )

    assert result.label == "Media"
    assert 0.5 <= result.score < 0.8


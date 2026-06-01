from app.brightdata.normalizers import normalize_comment, normalize_post, strip_profile_fields


def test_normalize_post_maps_common_brightdata_fields() -> None:
    raw = {
        "input": {"url": "https://www.facebook.com/NoticiasMerloBsAs/"},
        "post_id": "post-1",
        "post_url": "https://facebook.com/post/1",
        "post_text": "Robo en Padua",
        "published_at": "2026-05-26T12:00:00Z",
        "num_comments": 12,
        "likes": 5,
        "shares": 2,
    }

    post = normalize_post(raw)

    assert post.external_post_id == "post-1"
    assert post.source_url == "https://www.facebook.com/NoticiasMerloBsAs/"
    assert post.post_url == "https://facebook.com/post/1"
    assert post.comments_count == 12
    assert post.likes_count == 5
    assert post.shares_count == 2


def test_normalize_comment_discards_profile_fields_and_anonymizes() -> None:
    raw = {
        "input": {"url": "https://facebook.com/post/1"},
        "comment_id": "comment-1",
        "parent_comment_id": "parent-1",
        "comment_text": "Escribime a vecino@example.com o al 11 2345 6789",
        "published_at": "2026-05-26T12:00:00Z",
        "likes": 3,
        "replies": 1,
        "user_name": "Nombre Real",
        "user_id": "123",
        "user_url": "https://facebook.com/persona",
        "commentator_profile": "Nombre Real",
        "commentator_profile_url": "https://facebook.com/persona",
    }

    stripped = strip_profile_fields(raw)
    comment = normalize_comment(raw)

    assert "user_name" not in stripped
    assert "user_id" not in stripped
    assert "user_url" not in stripped
    assert "commentator_profile" not in stripped
    assert "commentator_profile_url" not in stripped
    assert comment.external_comment_id == "comment-1"
    assert comment.post_url == "https://facebook.com/post/1"
    assert "vecino@example.com" not in comment.comment_text_anonymized
    assert "[EMAIL]" in comment.comment_text_anonymized
    assert "[PHONE]" in comment.comment_text_anonymized


def test_normalize_comment_prefers_input_url_for_post_matching() -> None:
    raw = {
        "comment_id": "comment-1",
        "input": {"url": "https://www.facebook.com/reel/2153681762133092/"},
        "post_url": "https://www.facebook.com/video.php?v=2153681762133092&locale=en_US",
        "comment_text": "Comentario",
        "date_created": "2026-04-06T10:44:50.000Z",
    }

    comment = normalize_comment(raw)

    assert comment.post_url == "https://www.facebook.com/reel/2153681762133092/"

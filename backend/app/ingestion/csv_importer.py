import csv
from datetime import datetime
from io import TextIOBase

from app.ingestion.interfaces import IngestedComment, IngestedPost


REQUIRED_COLUMNS = {
    "post_external_id",
    "source_account_url",
    "post_published_at",
    "post_text",
    "comment_external_id",
    "author_external_id",
    "comment_published_at",
    "comment_text",
}


def parse_csv_import(file_obj: TextIOBase) -> list[IngestedPost]:
    reader = csv.DictReader(file_obj)
    missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise ValueError(f"CSV missing required columns: {missing_list}")

    posts: dict[str, IngestedPost] = {}
    comments_by_post: dict[str, list[IngestedComment]] = {}

    for row in reader:
        post_id = row["post_external_id"].strip()
        if post_id not in posts:
            posts[post_id] = IngestedPost(
                external_id=post_id,
                source_account_url=row["source_account_url"].strip(),
                published_at=datetime.fromisoformat(row["post_published_at"].strip()),
                text=row["post_text"].strip(),
                post_url=(row.get("post_url") or "").strip() or None,
                reactions_count=int(row.get("reactions_count") or 0),
                comments_count=int(row.get("comments_count") or 0),
                shares_count=int(row.get("shares_count") or 0),
                media_type=(row.get("media_type") or "text").strip() or "text",
            )
            comments_by_post[post_id] = []

        comment_id = row["comment_external_id"].strip()
        if comment_id:
            comments_by_post[post_id].append(
                IngestedComment(
                    external_id=comment_id,
                    external_author_id=row["author_external_id"].strip(),
                    published_at=datetime.fromisoformat(row["comment_published_at"].strip()),
                    text=row["comment_text"].strip(),
                    language=(row.get("language") or "es").strip() or "es",
                )
            )

    return [
        IngestedPost(
            **{
                **post.__dict__,
                "comments": comments_by_post.get(post_id, []),
                "comments_count": len(comments_by_post.get(post_id, [])),
            }
        )
        for post_id, post in posts.items()
    ]


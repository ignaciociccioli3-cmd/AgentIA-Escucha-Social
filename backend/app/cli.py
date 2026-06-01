import argparse
import sys

from app.db.session import SessionLocal
from app.services.brightdata_ingestion import (
    aggregate_daily_metrics,
    classify_comments,
    collect_page_posts,
    collect_post_comments,
    run_async,
    run_facebook_pipeline,
    seed_facebook_sources,
)
from app.services.pipeline import run_mock_merlo_pipeline


def seed_merlo() -> None:
    with SessionLocal() as session:
        result = run_mock_merlo_pipeline(session)
        session.commit()
        print(
            "Seeded Merlo mock data: "
            f"{result.posts_created} new posts, {result.comments_created} new comments, "
            f"{result.metrics_created} metrics, {result.drivers_created} drivers."
        )


def seed_sources(region: str) -> None:
    with SessionLocal() as session:
        sources = seed_facebook_sources(session, region)
        session.commit()
        print(f"Region: {region}")
        print(f"Sources seeded: {len(sources)}")


def collect_facebook_posts(region: str, num_posts: int, since_days: int, mock: bool) -> None:
    with SessionLocal() as session:
        result = run_async(
            collect_page_posts(
                session,
                region_name=region,
                num_of_posts=num_posts,
                since_days=since_days,
                mock=mock,
            )
        )
        session.commit()
        print(f"Region: {result.region}")
        print(f"Sources processed: {result.sources_processed}")
        print(f"Posts collected: {result.posts_collected}")
        print(f"Posts with comments: {result.posts_with_comments}")
        print(f"Top posts selected: {result.top_posts_selected}")


def collect_facebook_comments(region: str, top_posts: int, mock: bool) -> None:
    with SessionLocal() as session:
        result = run_async(
            collect_post_comments(session, region_name=region, top_posts=top_posts, mock=mock)
        )
        session.commit()
        print(f"Region: {result.region}")
        print(f"Top posts selected: {result.top_posts_selected}")
        print(f"Comments collected: {result.comments_collected}")


def classify(region: str) -> None:
    with SessionLocal() as session:
        result = classify_comments(session, region)
        session.commit()
        print(f"Region: {result.region}")
        print(f"Comments classified: {result.comments_classified}")


def aggregate(region: str) -> None:
    with SessionLocal() as session:
        result = aggregate_daily_metrics(session, region)
        session.commit()
        print(f"Region: {result.region}")
        print(f"Metrics created: {result.metrics_created}")
        print(f"Drivers created: {result.drivers_created}")


def run_pipeline(region: str, num_posts: int, top_posts: int, since_days: int, mock: bool) -> None:
    with SessionLocal() as session:
        result = run_async(
            run_facebook_pipeline(
                session,
                region_name=region,
                num_of_posts=num_posts,
                top_posts=top_posts,
                since_days=since_days,
                mock=mock,
            )
        )
        session.commit()
        print(f"Region: {region}")
        print(f"Sources processed: {result.posts.sources_processed}")
        print(f"Posts collected: {result.posts.posts_collected}")
        print(f"Posts with comments: {result.posts.posts_with_comments}")
        print(f"Top posts selected: {result.posts.top_posts_selected}")
        print(f"Comments collected: {result.comments.comments_collected}")
        print("Top topics:")
        for topic in result.top_topics:
            print(f"- {topic}")
        print("Drivers:")
        for driver in result.drivers:
            print(f"- {driver}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("seed-merlo")

    seed_parser = subparsers.add_parser("seed-sources")
    seed_parser.add_argument("--region", default="Merlo")

    posts_parser = subparsers.add_parser("collect-facebook-posts")
    posts_parser.add_argument("--region", default="Merlo")
    posts_parser.add_argument("--num-posts", type=int, default=10)
    posts_parser.add_argument("--since-days", type=int, default=2)
    posts_parser.add_argument("--mock", action="store_true")

    comments_parser = subparsers.add_parser("collect-facebook-comments")
    comments_parser.add_argument("--region", default="Merlo")
    comments_parser.add_argument("--top-posts", type=int, default=20)
    comments_parser.add_argument("--mock", action="store_true")

    classify_parser = subparsers.add_parser("classify-comments")
    classify_parser.add_argument("--region", default="Merlo")

    aggregate_parser = subparsers.add_parser("aggregate-daily")
    aggregate_parser.add_argument("--region", default="Merlo")

    pipeline_parser = subparsers.add_parser("run-facebook-pipeline")
    pipeline_parser.add_argument("--region", default="Merlo")
    pipeline_parser.add_argument("--num-posts", type=int, default=10)
    pipeline_parser.add_argument("--top-posts", type=int, default=20)
    pipeline_parser.add_argument("--since-days", type=int, default=2)
    pipeline_parser.add_argument("--mock", action="store_true")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "seed-merlo":
            seed_merlo()
        elif args.command == "seed-sources":
            seed_sources(args.region)
        elif args.command == "collect-facebook-posts":
            collect_facebook_posts(args.region, args.num_posts, args.since_days, args.mock)
        elif args.command == "collect-facebook-comments":
            collect_facebook_comments(args.region, args.top_posts, args.mock)
        elif args.command == "classify-comments":
            classify(args.region)
        elif args.command == "aggregate-daily":
            aggregate(args.region)
        elif args.command == "run-facebook-pipeline":
            run_pipeline(args.region, args.num_posts, args.top_posts, args.since_days, args.mock)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()

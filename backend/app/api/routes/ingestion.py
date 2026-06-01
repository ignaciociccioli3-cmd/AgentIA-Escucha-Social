from __future__ import annotations

from typing import Optional

from pydantic import BaseModel
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.services.brightdata_ingestion import (
    collect_page_posts,
    collect_post_comments,
    run_facebook_pipeline,
)

router = APIRouter(prefix="/ingestion/facebook", tags=["ingestion"])


class CollectPostsRequest(BaseModel):
    region: str = "Merlo"
    page_urls: Optional[list[str]] = None
    num_posts: int = 10
    since_days: int = 2
    mock: bool = False


class CollectCommentsRequest(BaseModel):
    region: str = "Merlo"
    post_urls: Optional[list[str]] = None
    top_posts: int = 20
    mock: bool = False


class RunPipelineRequest(BaseModel):
    region: str = "Merlo"
    num_posts: int = 10
    top_posts: int = 20
    since_days: int = 2
    mock: bool = False


@router.post("/posts")
async def collect_posts(payload: CollectPostsRequest, session: Session = Depends(get_session)) -> dict:
    result = await collect_page_posts(
        session,
        region_name=payload.region,
        page_urls=payload.page_urls,
        num_of_posts=payload.num_posts,
        since_days=payload.since_days,
        mock=payload.mock,
    )
    session.commit()
    return result.__dict__


@router.post("/comments")
async def collect_comments(payload: CollectCommentsRequest, session: Session = Depends(get_session)) -> dict:
    result = await collect_post_comments(
        session,
        region_name=payload.region,
        post_urls=payload.post_urls,
        top_posts=payload.top_posts,
        mock=payload.mock,
    )
    session.commit()
    return result.__dict__


@router.post("/run")
async def run_pipeline(payload: RunPipelineRequest, session: Session = Depends(get_session)) -> dict:
    result = await run_facebook_pipeline(
        session,
        region_name=payload.region,
        num_of_posts=payload.num_posts,
        top_posts=payload.top_posts,
        since_days=payload.since_days,
        mock=payload.mock,
    )
    session.commit()
    return {
        "posts": result.posts.__dict__,
        "comments": result.comments.__dict__,
        "classification": result.classification.__dict__,
        "aggregation": result.aggregation.__dict__,
        "top_topics": result.top_topics,
        "drivers": result.drivers,
    }

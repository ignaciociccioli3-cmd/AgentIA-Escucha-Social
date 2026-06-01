from datetime import datetime, timezone
from io import StringIO

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.ingestion.csv_importer import parse_csv_import
from app.models import Source
from app.schemas.api import CsvImportOut, PipelineRunOut, SourceCreate, SourceOut
from app.services.pipeline import process_ingested_posts, run_mock_merlo_pipeline

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/sources", response_model=SourceOut)
def create_source(payload: SourceCreate, session: Session = Depends(get_session)) -> Source:
    source = Source(**payload.model_dump())
    session.add(source)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Source already exists") from exc
    session.refresh(source)
    return source


@router.post("/import/csv", response_model=CsvImportOut)
async def import_csv(
    region_id: int = Query(...),
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> CsvImportOut:
    content = await file.read()
    try:
        posts = parse_csv_import(StringIO(content.decode("utf-8")))
        result = process_ingested_posts(session, region_id, posts)
        session.commit()
    except Exception as exc:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return CsvImportOut(imported_at=datetime.now(timezone.utc), result=PipelineRunOut(**result.__dict__))


@router.post("/run-pipeline", response_model=PipelineRunOut)
def run_pipeline(session: Session = Depends(get_session)) -> PipelineRunOut:
    result = run_mock_merlo_pipeline(session)
    session.commit()
    return PipelineRunOut(**result.__dict__)


@router.get("/sources", response_model=list[SourceOut])
def list_all_sources(session: Session = Depends(get_session)) -> list[Source]:
    return list(session.scalars(select(Source).order_by(Source.platform, Source.account_name)).all())

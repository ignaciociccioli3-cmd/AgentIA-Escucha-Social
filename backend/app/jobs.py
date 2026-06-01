from celery import Celery

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.pipeline import run_mock_merlo_pipeline


settings = get_settings()
celery_app = Celery("agentia", broker=settings.redis_url, backend=settings.redis_url)


@celery_app.task(name="pipeline.run_mock_merlo")
def run_mock_merlo_task() -> dict:
    with SessionLocal() as session:
        result = run_mock_merlo_pipeline(session)
        session.commit()
        return result.__dict__


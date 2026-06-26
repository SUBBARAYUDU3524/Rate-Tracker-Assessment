from django.conf import settings

from config.celery import app
from .services import seed_rates_from_parquet


@app.task
def seed_rates_from_default_path():
    result = seed_rates_from_parquet(settings.RATES_SEED_PATH)
    return result.__dict__

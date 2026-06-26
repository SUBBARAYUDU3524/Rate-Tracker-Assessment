from django.conf import settings
from django.core.management.base import BaseCommand

from rates.services import seed_rates_from_parquet


class Command(BaseCommand):
    help = "Load rate data from the provided Snappy-compressed Parquet seed file."

    def add_arguments(self, parser):
        parser.add_argument("--path", default=settings.RATES_SEED_PATH, help="Path to rates_seed.parquet")
        parser.add_argument("--batch-size", type=int, default=5000)
        parser.add_argument("--limit", type=int, default=None, help="Optional row limit for local smoke tests")

    def handle(self, *args, **options):
        result = seed_rates_from_parquet(
            options["path"],
            batch_size=options["batch_size"],
            limit=options["limit"],
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Seed import completed: "
                f"rows={result.rows_seen} inserted={result.inserted} "
                f"skipped={result.skipped} errors={result.errors}"
            )
        )

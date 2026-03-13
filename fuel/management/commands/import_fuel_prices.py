from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from fuel.models import FuelStation


class Command(BaseCommand):
    help = "Import fuel prices from the provided assessment CSV."

    def add_arguments(self, parser):
        parser.add_argument(
            "--path",
            default="fuel-prices-for-be-assessment.csv",
            help="Path to CSV file (default: fuel-prices-for-be-assessment.csv)",
        )
        parser.add_argument(
            "--truncate",
            action="store_true",
            help="Delete existing FuelStation rows before importing.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        path = Path(options["path"])
        if not path.exists():
            raise SystemExit(f"CSV not found: {path}")

        if options["truncate"]:
            self.stdout.write("Deleting existing FuelStation rows...")
            FuelStation.objects.all().delete()

        to_create: list[FuelStation] = []
        with path.open("r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                to_create.append(
                    FuelStation(
                        opis_truckstop_id=int(row["OPIS Truckstop ID"]),
                        truckstop_name=row["Truckstop Name"].strip(),
                        address=row["Address"].strip(),
                        city=row["City"].strip(),
                        state=row["State"].strip().upper(),
                        rack_id=int(row["Rack ID"]),
                        retail_price=Decimal(row["Retail Price"]),
                    )
                )

        FuelStation.objects.bulk_create(to_create, batch_size=1000)
        self.stdout.write(self.style.SUCCESS(f"Imported {len(to_create)} rows."))


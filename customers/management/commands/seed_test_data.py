"""
Management command to load test data for the customers app.

Usage:
    # Load all fixtures (valid + invalid tests)
    python manage.py seed_test_data

    # Load a specific fixture only
    python manage.py seed_test_data --fixture customers
    python manage.py seed_test_data --fixture orders

    # Clear existing seed data before loading
    python manage.py seed_test_data --flush

    # Dry run — validate without writing to the database
    python manage.py seed_test_data --dry-run
"""

import json
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from customers.models import Customers, Orders


# ──────────────────────────────────────────────
# KNOWN SEED IDs — used for targeted flush only
# ──────────────────────────────────────────────

SEED_CUSTOMER_IDS = [
    "00000000-0000-0000-0000-000000000001",   # Alice Johnson
    "00000000-0000-0000-0000-000000000002",   # Bob Smith
    "00000000-0000-0000-0000-000000000003",   # Charlie Brown
    "00000000-0000-0000-0000-000000000004",   # Diana Prince
    "00000000-0000-0000-0000-000000000005",   # Edward Norton
    "00000000-0000-0000-0000-000000000006",   # Fiona O'Brien
    "00000000-0000-0000-0000-000000000007",   # Gerard O'Connor
    "00000000-0000-0000-0000-000000000008",   # Hannah St.Claire
    "00000000-0000-0000-0000-000000000009",   # Ivan St.James
    "00000000-0000-0000-0000-000000000010",   # Clé Dupont
    "00000000-0000-0000-0000-000000000011",   # Ève Lefèvre
    "00000000-0000-0000-0000-000000000012",   # José García
    "00000000-0000-0000-0000-000000000013",   # Björn Müller
    "00000000-0000-0000-0000-000000000014",   # Renée Côté
    "00000000-0000-0000-0000-000000000015",   # Samuel Wright
    "00000000-0000-0000-0000-000000000016",   # Tessa Hill
    "00000000-0000-0000-0000-000000000017",   # Uma Patel
    "00000000-0000-0000-0000-000000000018",   # Victor St.John
    "00000000-0000-0000-0000-000000000019",   # Wéndeline D'Arcy
    "00000000-0000-0000-0000-000000000020",   # Xavier Østerberg
]

SEED_ORDER_IDS = [
    "00000000-0000-0000-0000-000000000201",   # Wireless Keyboard
    "00000000-0000-0000-0000-000000000202",   # USB-C Hub
    "00000000-0000-0000-0000-000000000203",   # Laptop Stand
    "00000000-0000-0000-0000-000000000204",   # Screen Cleaning Kit
    "00000000-0000-0000-0000-000000000205",   # Office Chair
    "00000000-0000-0000-0000-000000000206",   # Sticky Notes Pack
    "00000000-0000-0000-0000-000000000207",   # Ballpoint Pens
    "00000000-0000-0000-0000-000000000208",   # 4K Monitor
    "00000000-0000-0000-0000-000000000209",   # Mechanical Keyboard
    "00000000-0000-0000-0000-000000000210",   # Laptop Sleeve
    "00000000-0000-0000-0000-000000000211",   # Mouse Pad XL
    "00000000-0000-0000-0000-000000000212",   # Cable Management Kit
    "00000000-0000-0000-0000-000000000213",   # Ergonomic Mouse
    "00000000-0000-0000-0000-000000000214",   # Docking Station
    "00000000-0000-0000-0000-000000000215",   # Webcam HD
    "00000000-0000-0000-0000-000000000216",   # Microfibre Cloth
    "00000000-0000-0000-0000-000000000217",   # Screen Protector
    "00000000-0000-0000-0000-000000000218",   # Portable SSD 1TB
    "00000000-0000-0000-0000-000000000219",   # USB Flash Drive 64GB
    "00000000-0000-0000-0000-000000000220",   # Noise-Cancelling Headset
    "00000000-0000-0000-0000-000000000221",   # Stylus Pen
    "00000000-0000-0000-0000-000000000222",   # HDMI Cable 2m
    "00000000-0000-0000-0000-000000000223",   # Smart LED Desk Lamp
    "00000000-0000-0000-0000-000000000224",   # Power Bank 20000mAh
    "00000000-0000-0000-0000-000000000225",   # AA Batteries Pack
    "00000000-0000-0000-0000-000000000226",   # Thunderbolt 4 Cable
    "00000000-0000-0000-0000-000000000227",   # USB-C Charger 65W
    "00000000-0000-0000-0000-000000000228",   # Bluetooth Speaker
    "00000000-0000-0000-0000-000000000229",   # External DVD Drive
    "00000000-0000-0000-0000-000000000230",   # VGA to HDMI Adapter
    "00000000-0000-0000-0000-000000000231",   # Wrist Rest Pad
    "00000000-0000-0000-0000-000000000232",   # Portable Monitor 15.6
    "00000000-0000-0000-0000-000000000233",   # Mini Wireless Mouse
    "00000000-0000-0000-0000-000000000234",   # Standing Desk Frame
    "00000000-0000-0000-0000-000000000235",   # Dual Monitor Arm
    "00000000-0000-0000-0000-000000000236",   # Drawer Organiser Set
    "00000000-0000-0000-0000-000000000237",   # Ring Light 10-inch
    "00000000-0000-0000-0000-000000000238",   # Green Screen Backdrop
    "00000000-0000-0000-0000-000000000239",   # Laptop Cooling Pad
    "00000000-0000-0000-0000-000000000240",   # Ergonomic Keyboard
    "00000000-0000-0000-0000-000000000241",   # Monitor Light Bar
    "00000000-0000-0000-0000-000000000242",   # Desk Cable Tray
    "00000000-0000-0000-0000-000000000243",   # NAS Drive 4TB
    "00000000-0000-0000-0000-000000000244",   # Laptop Backpack
    "00000000-0000-0000-0000-000000000245",   # Smart Plug 4-pack
    "00000000-0000-0000-0000-000000000246",   # Document Scanner
    "00000000-0000-0000-0000-000000000247",   # Surge Protector 6-outlet
    "00000000-0000-0000-0000-000000000248",   # KVM Switch 2-port
    "00000000-0000-0000-0000-000000000249",   # Keyboard Wrist Rest
    "00000000-0000-0000-0000-000000000250",   # USB Microphone
]

FIXTURES_DIR = Path(__file__).resolve().parent.parent.parent / "fixtures"

# Each fixture entry defines:
#   file         — the valid records to insert
#   invalid_file — records expected to fail validation (never inserted)
#   model        — the Django model class
#   seed_ids     — known PKs used for --flush (valid records only)
#   fk_fields    — FK field name → model class (resolved before instantiation)
FIXTURES = {
    "customers": {
        "file":         FIXTURES_DIR / "customers.json",
        "invalid_file": FIXTURES_DIR / "customers_invalid.json",
        "model":        Customers,
        "seed_ids":     SEED_CUSTOMER_IDS,
        "fk_fields":    {},
    },
    "orders": {
        "file":         FIXTURES_DIR / "orders.json",
        "invalid_file": FIXTURES_DIR / "orders_invalid.json",
        "model":        Orders,
        "seed_ids":     SEED_ORDER_IDS,
        "fk_fields": {
            "customer": Customers,
        },
    },
}


class Command(BaseCommand):
    help = "Loads test seed data for the customers app with full model validation."

    def add_arguments(self, parser):
        parser.add_argument(
            "--fixture",
            type=str,
            choices=list(FIXTURES.keys()),
            default=None,
            help="Load a specific fixture only. Loads all if omitted.",
        )
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete existing seed records before loading.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Validate data without writing anything to the database.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        flush = options["flush"]
        fixture_filter = options["fixture"]

        fixtures_to_load = (
            {fixture_filter: FIXTURES[fixture_filter]}
            if fixture_filter
            else FIXTURES
        )

        if dry_run:
            self.stdout.write(self.style.WARNING("\n[DRY RUN] No data will be written.\n"))

        try:
            with transaction.atomic():
                for name, config in fixtures_to_load.items():
                    # ── 1. Insert valid records ──────────────────
                    self._process_valid(name, config, flush=flush, dry_run=dry_run)

                    # ── 2. Run invalid / injection tests ─────────
                    self._process_invalid(name, config)

                if dry_run:
                    raise DryRunAbort()

        except DryRunAbort:
            self.stdout.write(self.style.WARNING(
                "\n[DRY RUN] All checks passed. Transaction rolled back.\n"
            ))
        except CommandError:
            raise
        except Exception as e:
            raise CommandError(f"Unexpected error during seeding: {e}")

        if not dry_run:
            self.stdout.write(self.style.SUCCESS("\nSeed data loaded successfully.\n"))

    # ──────────────────────────────────────────────
    # VALID RECORDS
    # ──────────────────────────────────────────────

    def _process_valid(self, name, config, flush, dry_run):
        model = config["model"]
        fixture_file = config["file"]
        seed_ids = config["seed_ids"]
        fk_fields = config.get("fk_fields", {})

        self._section_header(f"[VALID] {name}")

        if not fixture_file.exists():
            raise CommandError(f"Fixture file not found: {fixture_file}")

        # ── Flush existing seed records ──────────────────────────
        if flush:
            deleted_count, _ = model.objects.filter(id__in=seed_ids).delete()
            label = f"Would delete {deleted_count}" if dry_run else f"Flushed {deleted_count}"
            self.stdout.write(f"  {label} existing seed record(s).")

        records = self._load_json(fixture_file)
        success_count = skip_count = 0

        for entry in records:
            pk = entry["pk"]
            fields = dict(entry["fields"])   # copy — avoid mutating fixture data

            if model.objects.filter(id=pk).exists():
                self.stdout.write(f"  ⏭  Skipped (already exists): {pk}")
                skip_count += 1
                continue

            try:
                self._resolve_fk_fields(fields, fk_fields, name)
                instance = model(id=pk, **fields)

                # full_clean() enforces in order:
                #   1. clean_fields() — RegexValidator, MinValueValidator, EmailField
                #   2. clean()        — SQL injection checks, cross-field logic
                #   3. validate_unique() — unique=True constraints
                instance.full_clean()

                if not dry_run:
                    instance.save()

                action = "[DRY RUN] Would insert" if dry_run else "Inserted"
                self.stdout.write(self.style.SUCCESS(
                    f"{action}: {self._label(instance)}"
                ))
                success_count += 1

            except ValidationError as e:
                self.stdout.write(self.style.ERROR(
                    f"Unexpected validation failure for pk={pk}: {e.message_dict}"
                ))
                raise CommandError(
                    f"Valid fixture '{name}' failed validation at pk={pk}. "
                    f"Check your fixture data."
                )

        self.stdout.write(f"\n  Summary: {success_count} inserted, {skip_count} skipped.")

    # ──────────────────────────────────────────────
    # INVALID / INJECTION TEST RECORDS
    # ──────────────────────────────────────────────

    def _process_invalid(self, name, config):
        model = config["model"]
        invalid_file = config.get("invalid_file")
        fk_fields = config.get("fk_fields", {})

        if not invalid_file or not invalid_file.exists():
            self.stdout.write(f"  ℹ  No invalid fixture file found for '{name}', skipping.")
            return

        self._section_header(f"[INVALID TESTS] {name} — none of these should be saved")

        records = self._load_json(invalid_file)
        passed = failed = 0

        for entry in records:
            pk = entry["pk"]
            fields = dict(entry["fields"])
            expected_error = entry.get("_expected_error", "Expected validation error")

            try:
                self._resolve_fk_fields(fields, fk_fields, name)
                instance = model(id=pk, **fields)
                instance.full_clean()

                # full_clean() passed — this record should have been rejected
                self.stdout.write(self.style.ERROR(
                    f"WARNING — invalid record was NOT rejected (pk={pk})\n"
                    f"Expected : {expected_error}\n"
                    f"Action   : Review your model validators"
                ))
                failed += 1

            except ValidationError as e:
                # Correctly rejected — this is the expected outcome
                errors = e.message_dict if hasattr(e, 'message_dict') else str(e)
                self.stdout.write(self.style.SUCCESS(
                    f"Correctly rejected (pk={pk})\n"
                    f"Expected : {expected_error}\n"
                    f"Got      : {errors}"
                ))
                passed += 1

            except CommandError:
                # FK resolution failed — log and continue rather than abort
                self.stdout.write(self.style.WARNING(
                    f"  ⏭  Skipped invalid test pk={pk} — FK dependency not loaded."
                ))

        self.stdout.write(
            f"\n  Validation tests: {passed} correctly rejected, {failed} slipped through."
        )

        if failed > 0:
            self.stdout.write(self.style.ERROR(
                f"\n    {failed} invalid record(s) passed validation in '{name}'. "
                f"Review your model validators."
            ))

    # ──────────────────────────────────────────────
    # HELPERS
    # ──────────────────────────────────────────────

    def _resolve_fk_fields(self, fields, fk_fields, fixture_name):
        """Resolve FK UUID strings to model instances in-place."""
        for field_name, fk_model in fk_fields.items():
            if field_name in fields:
                try:
                    fields[field_name] = fk_model.objects.get(id=fields[field_name])
                except fk_model.DoesNotExist:
                    raise CommandError(
                        f"FK lookup failed: {field_name}={fields[field_name]} "
                        f"not found. Load '{fixture_name}' customers fixture first."
                    )

    def _load_json(self, path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _section_header(self, title):
        self.stdout.write(f"\n{'─' * 55}")
        self.stdout.write(f"  {title}")
        self.stdout.write(f"{'─' * 55}")

    def _label(self, instance):
        if isinstance(instance, Customers):
            return f"{instance.firstname} {instance.surname} ({instance.email})"
        if isinstance(instance, Orders):
            return f"{instance.product_name} — qty: {instance.quantity}, price: £{instance.unit_price}"
        return str(instance.pk)


class DryRunAbort(Exception):
    """Raised to intentionally abort a dry-run transaction."""
    pass
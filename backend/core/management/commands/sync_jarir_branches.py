"""Import the saved official Saudi showroom list into the store database."""
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import StoreBranch


PROJECT_ROOT = Path(__file__).resolve().parents[4]
BRANCHES_PATH = PROJECT_ROOT / "frontend" / "src" / "data" / "jarirBranches.json"


class Command(BaseCommand):
    help = "مزامنة فروع جرير السعودية المحفوظة إلى قاعدة بيانات المتجر"

    @transaction.atomic
    def handle(self, *args, **options):
        if not BRANCHES_PATH.exists():
            raise CommandError(f"لم يُعثر على ملف الفروع: {BRANCHES_PATH}")

        source = json.loads(BRANCHES_PATH.read_text(encoding="utf-8"))
        branches = source.get("branches", [])
        if not branches:
            raise CommandError("ملف الفروع لا يحتوي على بيانات")

        # Hide branches from an older saved snapshot, while preserving manual rows.
        StoreBranch.objects.filter(source_id__isnull=False).update(is_active=False)

        created_count = 0
        updated_count = 0
        for sort_order, item in enumerate(branches, start=1):
            source_id = str(item.get("source_id", "")).strip()
            if not source_id:
                raise CommandError("يوجد فرع بلا معرّف مصدر")

            branch, created = StoreBranch.objects.update_or_create(
                source_id=source_id,
                defaults={
                    "name": item["name"][:120],
                    "city": item["city"][:80],
                    "address": item["address"][:240],
                    "phone": item.get("phone", "")[:30],
                    "opening_hours": item.get("opening_hours", "")[:160],
                    "map_url": item.get("map_url", ""),
                    "latitude": item.get("latitude"),
                    "longitude": item.get("longitude"),
                    "is_active": True,
                    "sort_order": sort_order,
                },
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"اكتملت مزامنة الفروع: {created_count} جديد، {updated_count} محدّث."
        ))
        self.stdout.write(f"مصدر البيانات: {source.get('source_url', 'غير محدد')}")

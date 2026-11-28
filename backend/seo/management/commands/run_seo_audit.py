from django.core.management.base import BaseCommand

from seo.audit_engine import execute_seo_audit
from seo.models import SeoScanRun


class Command(BaseCommand):
    help = "Run an automated SEO audit across public site routes."

    def add_arguments(self, parser):
        parser.add_argument("--scope", default="full_site", help="Audit scope: full_site, products, categories, articles, single_url")
        parser.add_argument("--url", default="", help="Target URL path when --scope=single_url")
        parser.add_argument("--crawl-mode", default="auto", help="Crawl mode: auto, http, internal")

    def handle(self, *args, **options):
        scan_run = SeoScanRun.objects.create(
            trigger_type=SeoScanRun.TriggerType.MANUAL,
            status=SeoScanRun.Status.QUEUED,
            target_scope=options["scope"],
            target_url=options["url"],
        )
        execute_seo_audit(scan_run=scan_run, crawl_mode=options["crawl_mode"])
        self.stdout.write(
            self.style.SUCCESS(
                f"SEO Audit #{scan_run.pk} finished ({scan_run.status}): "
                f"{scan_run.pages_scanned} pages, score={scan_run.score}/100, "
                f"issues={scan_run.issues_found} (critical={scan_run.critical_count})."
            )
        )

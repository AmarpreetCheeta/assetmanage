from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from inventory.models import (
    Asset,
    Category,
    Company,
    CustomField,
    Department,
    Location,
    MaintenanceTicket,
    SavedReport,
    UserProfile,
    Vendor,
)


class Command(BaseCommand):
    help = "Create demo companies, users, reference data, assets, and reports."

    @transaction.atomic
    def handle(self, *args, **options):
        acme, _ = Company.objects.get_or_create(code="acme", defaults={"name": "Acme Manufacturing", "industry": "Manufacturing"})
        zen, _ = Company.objects.get_or_create(code="zen", defaults={"name": "Zen Hospitals", "industry": "Healthcare"})

        self.create_user("admin@acme.test", acme, UserProfile.ROLE_ADMIN)
        self.create_user("manager@zen.test", zen, UserProfile.ROLE_MANAGER)

        for company in [acme, zen]:
            laptop, _ = Category.objects.get_or_create(company=company, name="Laptop", defaults={"depreciation_rate": 25})
            machine, _ = Category.objects.get_or_create(company=company, name="Machinery", defaults={"depreciation_rate": 12})
            hq, _ = Location.objects.get_or_create(company=company, name="Head Office")
            plant, _ = Location.objects.get_or_create(company=company, name="Main Facility")
            Department.objects.get_or_create(company=company, name="Operations")
            Department.objects.get_or_create(company=company, name="Finance")
            vendor, _ = Vendor.objects.get_or_create(company=company, name="Global Supplies")
            CustomField.objects.get_or_create(company=company, name="Risk Level", defaults={"field_type": CustomField.TYPE_CHOICE, "choices": "Low\nMedium\nHigh", "show_in_list": True})
            CustomField.objects.get_or_create(company=company, name="Calibration Due", defaults={"field_type": CustomField.TYPE_DATE})
            Asset.objects.get_or_create(
                company=company,
                asset_tag=f"{company.code.upper()}-LAP-001",
                defaults={
                    "name": "Dell Latitude 5450",
                    "serial_number": f"{company.code.upper()}SN001",
                    "category": laptop,
                    "location": hq,
                    "vendor": vendor,
                    "status": Asset.STATUS_ASSIGNED,
                    "assigned_to": "Priya Shah",
                    "purchase_date": timezone.localdate().replace(year=timezone.localdate().year - 1),
                    "purchase_cost": 85000,
                },
            )
            asset, _ = Asset.objects.get_or_create(
                company=company,
                asset_tag=f"{company.code.upper()}-MCH-001",
                defaults={
                    "name": "Packaging Line Motor",
                    "serial_number": f"{company.code.upper()}MTR001",
                    "category": machine,
                    "location": plant,
                    "vendor": vendor,
                    "status": Asset.STATUS_MAINTENANCE,
                    "purchase_date": timezone.localdate().replace(year=timezone.localdate().year - 2),
                    "purchase_cost": 240000,
                },
            )
            MaintenanceTicket.objects.get_or_create(company=company, asset=asset, title="Quarterly inspection", defaults={"status": MaintenanceTicket.STATUS_OPEN})
            SavedReport.objects.get_or_create(
                company=company,
                name="Asset Register",
                defaults={"columns": ["asset_tag", "name", "category", "status", "location", "purchase_cost", "book_value"], "file_format": SavedReport.FORMAT_XLSX},
            )

        self.stdout.write(self.style.SUCCESS("Demo data created. Password for demo users: DemoPass123!"))

    def create_user(self, username, company, role):
        user, created = User.objects.get_or_create(username=username, defaults={"email": username, "first_name": username.split("@")[0]})
        if created:
            user.set_password("DemoPass123!")
            user.save()
        UserProfile.objects.update_or_create(user=user, defaults={"company": company, "role": role})

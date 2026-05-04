from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Asset, Category, Company, Location, SavedReport, UserProfile


class TenantIsolationTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name="Alpha Ltd", code="alpha")
        self.company_b = Company.objects.create(name="Beta Ltd", code="beta")
        self.user_a = User.objects.create_user("alpha@example.com", password="pass12345")
        self.user_b = User.objects.create_user("beta@example.com", password="pass12345")
        UserProfile.objects.create(user=self.user_a, company=self.company_a, role=UserProfile.ROLE_ADMIN)
        UserProfile.objects.create(user=self.user_b, company=self.company_b, role=UserProfile.ROLE_ADMIN)
        category_a = Category.objects.create(company=self.company_a, name="Laptop")
        category_b = Category.objects.create(company=self.company_b, name="Vehicle")
        self.asset_a = Asset.objects.create(company=self.company_a, asset_tag="A-001", name="Alpha Laptop", category=category_a)
        self.asset_b = Asset.objects.create(company=self.company_b, asset_tag="B-001", name="Beta Truck", category=category_b)

    def test_asset_list_is_company_scoped(self):
        self.client.login(username="alpha@example.com", password="pass12345")
        response = self.client.get(reverse("asset_list"))
        self.assertContains(response, "Alpha Laptop")
        self.assertNotContains(response, "Beta Truck")

    def test_asset_detail_blocks_other_company(self):
        self.client.login(username="alpha@example.com", password="pass12345")
        response = self.client.get(reverse("asset_detail", args=[self.asset_b.pk]))
        self.assertEqual(response.status_code, 404)

    def test_report_download_is_company_scoped(self):
        report = SavedReport.objects.create(
            company=self.company_a,
            name="Alpha Register",
            columns=["asset_tag", "name"],
            file_format=SavedReport.FORMAT_CSV,
        )
        self.client.login(username="alpha@example.com", password="pass12345")
        response = self.client.get(reverse("report_download", args=[report.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "A-001")
        self.assertNotContains(response, "B-001")


class AssetFormTests(TestCase):
    def test_asset_create_uses_only_company_reference_data(self):
        company = Company.objects.create(name="Acme", code="acme")
        other = Company.objects.create(name="Other", code="other")
        user = User.objects.create_user("admin@example.com", password="pass12345")
        UserProfile.objects.create(user=user, company=company, role=UserProfile.ROLE_ADMIN)
        category = Category.objects.create(company=company, name="IT")
        Location.objects.create(company=other, name="Hidden")
        self.client.login(username="admin@example.com", password="pass12345")
        response = self.client.get(reverse("asset_create"))
        self.assertContains(response, category.name)
        self.assertNotContains(response, "Hidden")

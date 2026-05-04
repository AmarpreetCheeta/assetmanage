import csv
from io import BytesIO, StringIO

from django.http import HttpResponse
from openpyxl import Workbook

from .models import Asset, CustomField


def filtered_assets(company, filters):
    qs = Asset.objects.select_related("category", "location", "department", "vendor").filter(company=company)
    if filters.get("status"):
        qs = qs.filter(status=filters["status"])
    if filters.get("category"):
        qs = qs.filter(category_id=filters["category"])
    return qs


def column_label(company, column):
    labels = {
        "asset_tag": "Asset Tag",
        "name": "Name",
        "serial_number": "Serial Number",
        "category": "Category",
        "status": "Status",
        "location": "Location",
        "department": "Department",
        "vendor": "Vendor",
        "assigned_to": "Assigned To",
        "purchase_date": "Purchase Date",
        "purchase_cost": "Purchase Cost",
        "warranty_expiry": "Warranty Expiry",
        "book_value": "Book Value",
    }
    if column.startswith("custom:"):
        field = CustomField.objects.filter(company=company, pk=column.split(":", 1)[1]).first()
        return field.name if field else column
    return labels.get(column, column)


def column_value(asset, column):
    if column.startswith("custom:"):
        return asset.custom_values.get(column.split(":", 1)[1], "")
    value = getattr(asset, column)
    if column in {"category", "location", "department", "vendor"}:
        return str(value) if value else ""
    if column == "status":
        return asset.get_status_display()
    return value if value is not None else ""


def report_response(report):
    rows = filtered_assets(report.company, report.filters)
    headers = [column_label(report.company, column) for column in report.columns]
    filename = report.name.lower().replace(" ", "-")
    if report.file_format == "csv":
        buffer = StringIO()
        writer = csv.writer(buffer)
        writer.writerow(headers)
        for asset in rows:
            writer.writerow([column_value(asset, column) for column in report.columns])
        response = HttpResponse(buffer.getvalue(), content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
        return response

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Assets"
    sheet.append(headers)
    for asset in rows:
        sheet.append([column_value(asset, column) for column in report.columns])
    stream = BytesIO()
    workbook.save(stream)
    response = HttpResponse(
        stream.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
    return response

"""Rapor görüntüleri (şartname 7): merkez sayfa + rapor tablosu + Excel."""
from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils.text import slugify

from accounts.decorators import role_required
from factories.models import Factory
from warehouses.models import Warehouse

from .exports import report_to_xlsx
from .registry import REPORTS_BY_SLUG, report_categories

VIEW_ROLES = ("factory_manager", "warehouse_staff")


def _parse_date(raw):
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def _parse_params(request):
    return {
        "start": _parse_date(request.GET.get("baslangic")),
        "end": _parse_date(request.GET.get("bitis")),
        "factory": request.GET.get("fabrika") or None,
        "warehouse": request.GET.get("depo") or None,
        "status": request.GET.get("durum") or None,
    }


def _filter_subtitle(report, params):
    parts = []
    if "date_range" in report["filters"] and (params["start"] or params["end"]):
        parts.append(f"Tarih: {params['start'] or '…'} — {params['end'] or '…'}")
    if params["factory"]:
        f = Factory.objects.filter(pk=params["factory"]).first()
        if f:
            parts.append(f"Fabrika: {f.name}")
    if params["warehouse"]:
        w = Warehouse.objects.filter(pk=params["warehouse"]).first()
        if w:
            parts.append(f"Depo: {w.name}")
    if params["status"]:
        parts.append(f"Filtre: {params['status']}")
    return " · ".join(parts)


@login_required
@role_required(*VIEW_ROLES)
def report_index(request):
    return render(request, "reports/index.html", {"categories": report_categories()})


@login_required
@role_required(*VIEW_ROLES)
def report_detail(request, slug):
    report = REPORTS_BY_SLUG.get(slug)
    if not report:
        raise Http404("Rapor bulunamadı.")
    params = _parse_params(request)
    data = report["build"](params)
    ctx = {
        "report": report,
        "data": data,
        "params": params,
        "raw": {
            "baslangic": request.GET.get("baslangic", ""),
            "bitis": request.GET.get("bitis", ""),
            "fabrika": request.GET.get("fabrika", ""),
            "depo": request.GET.get("depo", ""),
            "durum": request.GET.get("durum", ""),
        },
        "factories": Factory.objects.all() if {"factory"} & set(report["filters"]) else None,
        "warehouses": Warehouse.objects.select_related("factory")
        if {"warehouse"} & set(report["filters"]) else None,
        "status_choices": report.get("status_choices"),
        "status_label": report.get("status_label", "Durum"),
        "query_string": request.GET.urlencode(),
    }
    return render(request, "reports/detail.html", ctx)


@login_required
@role_required(*VIEW_ROLES)
def report_export(request, slug):
    report = REPORTS_BY_SLUG.get(slug)
    if not report:
        raise Http404("Rapor bulunamadı.")
    params = _parse_params(request)
    data = report["build"](params)
    content = report_to_xlsx(
        report["title"].upper(), data["columns"], data["rows"],
        summary=data.get("summary"), subtitle=_filter_subtitle(report, params),
    )
    resp = HttpResponse(
        content,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    fname = slugify(report["title"]) or "rapor"
    resp["Content-Disposition"] = f'attachment; filename="{fname}.xlsx"'
    return resp

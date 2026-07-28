"""Teklif goruntuleri."""
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import manager_required, role_required
from core.models import AuditLog
from core.utils import log_action

from products.models import Product

from .exports import monthly_analysis_xlsx, performance_form_xlsx, quotes_list_xlsx
from .forms import QuoteForm, QuoteLineFormSet
from .models import Quote, QuoteStatus
from .pdf import generate_quote_pdf

XLSX_CT = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _xlsx_response(data, filename):
    resp = HttpResponse(data, content_type=XLSX_CT)
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp

logger = logging.getLogger(__name__)

SALES_ROLES = ("factory_manager",)


def _products_json():
    """Formda ürün arama + otomatik doldurma için ürün listesi."""
    return [
        {"id": str(p.pk), "name": p.name, "code": p.code, "unit": p.get_unit_display()}
        for p in Product.objects.filter(is_active=True).order_by("name")
    ]


@login_required
def quote_list(request):
    quotes = Quote.objects.select_related("customer", "salesperson").all()
    q = request.GET.get("q", "").strip()
    if q:
        quotes = quotes.filter(Q(number__icontains=q) | Q(customer__name__icontains=q))
    status = request.GET.get("durum")
    if status:
        quotes = quotes.filter(status=status)
    return render(
        request,
        "quotes/list.html",
        {"quotes": quotes, "q": q, "status_choices": QuoteStatus.choices, "selected_status": status},
    )


@login_required
def quote_detail(request, pk):
    quote = get_object_or_404(Quote.objects.select_related("customer"), pk=pk)
    return render(request, "quotes/detail.html", {"quote": quote})


def _save_quote(request, form, formset, quote):
    with transaction.atomic():
        quote = form.save(commit=False)
        if quote.prepared_by_id is None:
            quote.prepared_by = request.user
        quote.save()
        formset.instance = quote
        formset.save()
    return quote


@login_required
@role_required(*SALES_ROLES)
def quote_create(request):
    if request.method == "POST":
        form = QuoteForm(request.POST)
        formset = QuoteLineFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            quote = _save_quote(request, form, formset, None)
            log_action(AuditLog.ACTION_CREATE, quote)
            messages.success(request, f"Teklif oluşturuldu: {quote.number}")
            return redirect("quotes:detail", pk=quote.pk)
    else:
        form = QuoteForm(initial={"quote_date": timezone.localdate()})
        formset = QuoteLineFormSet()
    return render(
        request, "quotes/form.html",
        {"form": form, "formset": formset, "title": "Yeni Teklif",
         "products_json": _products_json()},
    )


@login_required
@role_required(*SALES_ROLES)
def quote_update(request, pk):
    quote = get_object_or_404(Quote, pk=pk)
    if request.method == "POST":
        form = QuoteForm(request.POST, instance=quote)
        formset = QuoteLineFormSet(request.POST, instance=quote)
        if form.is_valid() and formset.is_valid():
            quote = _save_quote(request, form, formset, quote)
            log_action(AuditLog.ACTION_UPDATE, quote)
            messages.success(request, "Teklif güncellendi.")
            return redirect("quotes:detail", pk=quote.pk)
    else:
        form = QuoteForm(instance=quote)
        formset = QuoteLineFormSet(instance=quote)
    return render(
        request, "quotes/form.html",
        {"form": form, "formset": formset, "title": f"Teklif: {quote.number}",
         "products_json": _products_json()},
    )


@login_required
@manager_required
def quote_delete(request, pk):
    quote = get_object_or_404(Quote, pk=pk)
    if request.method == "POST":
        quote.delete()
        log_action(AuditLog.ACTION_DELETE, quote)
        messages.warning(request, "Teklif silindi.")
        return redirect("quotes:list")
    return render(
        request, "confirm_delete.html",
        {"object": quote, "title": "Teklifi Sil", "cancel_url": "quotes:list"},
    )


@login_required
@role_required(*SALES_ROLES)
def quote_set_status(request, pk, status):
    quote = get_object_or_404(Quote, pk=pk)
    if status not in QuoteStatus.values:
        messages.error(request, "Geçersiz durum.")
        return redirect("quotes:detail", pk=pk)
    quote.status = status
    quote.save(update_fields=["status", "updated_at"])
    log_action(AuditLog.ACTION_UPDATE, quote, new_value={"status": status})
    messages.success(request, f"Teklif durumu güncellendi: {quote.get_status_display()}")

    # Teklif onaylanınca otomatik sipariş oluştur (henüz yoksa)
    if status == QuoteStatus.APPROVED and not quote.orders.exists():
        from orders.services import create_order_from_quote
        order = create_order_from_quote(quote, request.user)
        log_action(AuditLog.ACTION_CREATE, order)
        messages.info(
            request,
            "Onaylanan tekliften otomatik sipariş oluşturuldu. "
            "Müşteri sipariş numarasını sipariş kartından girebilirsiniz.",
        )
        return redirect("orders:detail", pk=order.pk)
    return redirect("quotes:detail", pk=pk)


@login_required
def quote_pdf(request, pk):
    quote = get_object_or_404(Quote.objects.select_related("customer"), pk=pk)
    # ?para=TL|EUR|USD ile teklifin para birimini geçici olarak değiştir (TL/€/$ çıktısı)
    para = request.GET.get("para")
    if para in ("TL", "EUR", "USD"):
        quote.currency = para
    pdf_bytes = None
    # Once ERMAKS Excel sablonundan birebir uret (Windows + Excel varsa)
    try:
        from .xlsx_pdf import excel_available, generate_quote_pdf_excel
        if excel_available():
            pdf_bytes = generate_quote_pdf_excel(quote)
    except Exception:
        logger.exception("Excel PDF üretimi başarısız, reportlab'a düşülüyor")
        pdf_bytes = None
    # Yedek: reportlab (Linux/Docker veya Excel yoksa)
    if not pdf_bytes:
        pdf_bytes = generate_quote_pdf(quote)
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="Teklif-{quote.number}.pdf"'
    return response


@login_required
@manager_required
def export_quotes_list(request):
    quotes = Quote.objects.select_related("customer", "salesperson").prefetch_related("lines").all()
    return _xlsx_response(quotes_list_xlsx(quotes), "Teklif-Listesi.xlsx")


@login_required
@manager_required
def export_performance(request):
    return _xlsx_response(performance_form_xlsx(), "Teklif-Performans-Formu.xlsx")


@login_required
@manager_required
def export_monthly(request):
    year = request.GET.get("yil")
    year = int(year) if year and year.isdigit() else None
    return _xlsx_response(monthly_analysis_xlsx(year), "Teklif-Veri-Analiz-Formu.xlsx")


@login_required
@role_required(*SALES_ROLES)
def quote_convert(request, pk):
    """Onaylanan teklifi siparise donusturur (sartname 7)."""
    quote = get_object_or_404(Quote, pk=pk)
    if not quote.can_convert:
        messages.error(request, "Yalnızca onaylanmış ve henüz siparişe dönüşmemiş teklifler dönüştürülebilir.")
        return redirect("quotes:detail", pk=pk)

    from orders.services import create_order_from_quote
    order = create_order_from_quote(quote, request.user)
    log_action(AuditLog.ACTION_CREATE, order)
    messages.success(request, "Sipariş oluşturuldu. Müşteri sipariş numarasını girebilirsiniz.")
    return redirect("orders:detail", pk=order.pk)

"""Stok islem goruntuleri."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils.dateparse import parse_date

from core.models import AuditLog
from core.utils import log_action

from .forms import AdjustForm, BaseMovementForm, TransferForm
from .models import MovementType, StockItem, StockMovement
from .services import create_movement


def _require_stock_permission(user):
    if not user.can_manage_stock:
        raise PermissionDenied("Stok işlemi yapma yetkiniz yok.")


@login_required
def movement_list(request):
    movements = StockMovement.objects.filter(
        factory__in=request.user.accessible_factories()
    ).select_related("factory", "warehouse", "target_warehouse", "product", "created_by")

    q = request.GET.get("q", "").strip()
    if q:
        movements = movements.filter(
            Q(number__icontains=q)
            | Q(product__name__icontains=q)
            | Q(product__code__icontains=q)
        )
    factory_id = request.GET.get("fabrika")
    if factory_id:
        movements = movements.filter(factory_id=factory_id)
    wh_id = request.GET.get("depo")
    if wh_id:
        movements = movements.filter(Q(warehouse_id=wh_id) | Q(target_warehouse_id=wh_id))
    mtype = request.GET.get("tur")
    if mtype:
        movements = movements.filter(movement_type=mtype)
    date_from = request.GET.get("baslangic")
    if date_from and parse_date(date_from):
        movements = movements.filter(created_at__date__gte=parse_date(date_from))
    date_to = request.GET.get("bitis")
    if date_to and parse_date(date_to):
        movements = movements.filter(created_at__date__lte=parse_date(date_to))

    context = {
        "movements": movements[:500],
        "q": q,
        "factories": request.user.accessible_factories(),
        "type_choices": MovementType.choices,
        "filters": {
            "fabrika": factory_id, "depo": wh_id, "tur": mtype,
            "baslangic": date_from, "bitis": date_to,
        },
    }
    return render(request, "inventory/list.html", context)


@login_required
def stock_list(request):
    """Anlik stok durumu (depo + urun bazinda)."""
    items = StockItem.objects.filter(
        warehouse__factory__in=request.user.accessible_factories()
    ).select_related("product", "warehouse", "warehouse__factory")

    q = request.GET.get("q", "").strip()
    if q:
        items = items.filter(Q(product__name__icontains=q) | Q(product__code__icontains=q))
    factory_id = request.GET.get("fabrika")
    if factory_id:
        items = items.filter(warehouse__factory_id=factory_id)
    if request.GET.get("dusuk") == "1":
        from django.db.models import F
        items = items.filter(product__min_stock__gt=0, quantity__lt=F("product__min_stock"))

    return render(
        request,
        "inventory/stock_list.html",
        {
            "items": items.order_by("warehouse__factory__name", "product__name"),
            "q": q,
            "factories": request.user.accessible_factories(),
            "selected_factory": factory_id,
            "dusuk": request.GET.get("dusuk"),
        },
    )


def _handle_movement(request, form_class, movement_type, title, help_text):
    _require_stock_permission(request.user)
    if request.method == "POST":
        form = form_class(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            cd = form.cleaned_data
            try:
                movement = create_movement(
                    movement_type=movement_type,
                    warehouse=cd["warehouse"],
                    product=cd["product"],
                    quantity=cd["quantity"],
                    user=request.user,
                    target_warehouse=cd.get("target_warehouse"),
                    description=cd.get("description", ""),
                    document=cd.get("document"),
                )
            except ValidationError as exc:
                for msg in exc.messages:
                    form.add_error(None, msg)
            else:
                log_action(AuditLog.ACTION_CREATE, movement)
                messages.success(
                    request, f"{movement.get_movement_type_display()} kaydedildi: {movement.number}"
                )
                return redirect("inventory:list")
    else:
        form = form_class(user=request.user)
    return render(
        request,
        "inventory/movement_form.html",
        {"form": form, "title": title, "help_text": help_text, "movement_type": movement_type},
    )


@login_required
def stock_in(request):
    return _handle_movement(
        request, BaseMovementForm, MovementType.IN,
        "Stok Girişi", "Seçilen depoya ürün girişi yapar.",
    )


@login_required
def stock_out(request):
    return _handle_movement(
        request, BaseMovementForm, MovementType.OUT,
        "Stok Çıkışı", "Seçilen depodan ürün çıkışı yapar. Stok eksiye düşürülemez.",
    )


@login_required
def stock_transfer(request):
    return _handle_movement(
        request, TransferForm, MovementType.TRANSFER,
        "Transfer", "Depolar veya fabrikalar arası stok transferi.",
    )


@login_required
def stock_adjust(request):
    return _handle_movement(
        request, AdjustForm, MovementType.ADJUST,
        "Sayım Düzeltmesi", "Sayılan yeni miktarı girin; sistem farkı hesaplar.",
    )

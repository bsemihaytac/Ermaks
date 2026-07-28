"""Urun ve kategori CRUD goruntuleri."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import manager_required
from core.models import AuditLog
from core.utils import log_action, model_to_dict_safe

from .forms import ProductCategoryForm, ProductForm
from .models import Product, ProductCategory, ProductType, Unit


@login_required
def product_list(request):
    products = Product.objects.select_related("category").all()
    q = request.GET.get("q", "").strip()
    if q:
        products = products.filter(Q(name__icontains=q) | Q(code__icontains=q))
    ptype = request.GET.get("tur")
    if ptype:
        products = products.filter(product_type=ptype)
    category = request.GET.get("kategori")
    if category:
        products = products.filter(category_id=category)
    return render(
        request,
        "products/list.html",
        {
            "products": products,
            "q": q,
            "type_choices": ProductType.choices,
            "selected_type": ptype,
            "categories": ProductCategory.objects.all(),
            "selected_category": category,
        },
    )


@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    stock_items = product.stock_items.select_related("warehouse", "warehouse__factory")
    return render(
        request,
        "products/detail.html",
        {"product": product, "stock_items": stock_items},
    )


@manager_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            log_action(AuditLog.ACTION_CREATE, product, new_value=model_to_dict_safe(product))
            messages.success(request, "Ürün oluşturuldu.")
            return redirect("products:list")
    else:
        form = ProductForm()
    return render(request, "products/form.html", {"form": form, "title": "Yeni Ürün"})


@manager_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    old = model_to_dict_safe(product)
    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            product = form.save()
            log_action(AuditLog.ACTION_UPDATE, product, old_value=old, new_value=model_to_dict_safe(product))
            messages.success(request, "Ürün güncellendi.")
            return redirect("products:list")
    else:
        form = ProductForm(instance=product)
    return render(
        request,
        "products/form.html",
        {"form": form, "title": f"Ürün: {product.name}"},
    )


@manager_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        product.delete()
        log_action(AuditLog.ACTION_DELETE, product)
        messages.warning(request, "Ürün pasife alındı.")
        return redirect("products:list")
    return render(
        request,
        "confirm_delete.html",
        {"object": product, "title": "Ürünü Sil", "cancel_url": "products:list"},
    )


# --- Kategoriler ---
@manager_required
def category_list(request):
    if request.method == "POST":
        form = ProductCategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            log_action(AuditLog.ACTION_CREATE, cat)
            messages.success(request, "Kategori eklendi.")
            return redirect("products:category_list")
    else:
        form = ProductCategoryForm()
    categories = ProductCategory.objects.all()
    return render(
        request,
        "products/category_list.html",
        {"categories": categories, "form": form},
    )

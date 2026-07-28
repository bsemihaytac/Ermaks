"""Stok islem formlari."""
from django import forms

from warehouses.models import Warehouse
from products.models import Product

from .models import MovementType


class BaseMovementForm(forms.Form):
    """Stok giris/cikis ortak formu."""

    warehouse = forms.ModelChoiceField(
        queryset=Warehouse.objects.none(), label="Depo",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    product = forms.ModelChoiceField(
        queryset=Product.objects.filter(is_active=True), label="Ürün",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    quantity = forms.DecimalField(
        label="Miktar", max_digits=16, decimal_places=3, min_value=0.001,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.001"}),
    )
    description = forms.CharField(
        label="Açıklama", required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}),
    )
    document = forms.FileField(
        label="Belge / dosya", required=False,
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["warehouse"].queryset = Warehouse.objects.filter(
                factory__in=user.accessible_factories(), is_active=True
            ).select_related("factory")


class TransferForm(BaseMovementForm):
    """Depolar / fabrikalar arasi transfer."""

    target_warehouse = forms.ModelChoiceField(
        queryset=Warehouse.objects.none(), label="Hedef depo",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    field_order = ["warehouse", "target_warehouse", "product", "quantity", "description", "document"]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, user=user, **kwargs)
        if user is not None:
            self.fields["target_warehouse"].queryset = Warehouse.objects.filter(
                factory__in=user.accessible_factories(), is_active=True
            ).select_related("factory")

    def clean(self):
        cleaned = super().clean()
        src = cleaned.get("warehouse")
        dst = cleaned.get("target_warehouse")
        if src and dst and src == dst:
            raise forms.ValidationError("Kaynak ve hedef depo aynı olamaz.")
        return cleaned


class AdjustForm(BaseMovementForm):
    """Sayim duzeltmesi: miktar = sayilan yeni mutlak stok."""

    quantity = forms.DecimalField(
        label="Sayılan miktar (yeni stok)", max_digits=16, decimal_places=3, min_value=0,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.001"}),
    )

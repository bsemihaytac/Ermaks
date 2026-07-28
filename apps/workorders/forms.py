from django import forms
from django.contrib.auth import get_user_model
from django.forms import inlineformset_factory

from products.models import Product
from warehouses.models import Warehouse

from .models import WorkOrder, WorkOrderMaterial

User = get_user_model()


class WorkOrderForm(forms.ModelForm):
    class Meta:
        model = WorkOrder
        fields = ["source_order", "product", "planned_quantity", "produced_quantity",
                  "factory", "machine", "responsible", "target_warehouse",
                  "start_date", "deadline", "description", "status"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "deadline": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_active=True)
        self.fields["responsible"].queryset = User.objects.filter(is_active=True)
        self.fields["responsible"].required = False
        self.fields["machine"].required = False
        self.fields["source_order"].required = False
        if user is not None:
            facs = user.accessible_factories()
            self.fields["factory"].queryset = facs.filter(is_active=True)
            self.fields["target_warehouse"].queryset = Warehouse.objects.filter(
                factory__in=facs, is_active=True).select_related("factory")
        for name, field in self.fields.items():
            selects = ("source_order", "product", "factory", "machine",
                       "responsible", "target_warehouse", "status")
            field.widget.attrs.setdefault("class", "form-select" if name in selects else "form-control")
        for dname in ("start_date", "deadline"):
            self.fields[dname].input_formats = ["%Y-%m-%d"]


class WorkOrderMaterialForm(forms.ModelForm):
    class Meta:
        model = WorkOrderMaterial
        fields = ["product", "quantity", "unit", "source_warehouse"]
        widgets = {
            "product": forms.Select(attrs={"class": "form-select form-select-sm"}),
            "quantity": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.001"}),
            "unit": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "adet"}),
            "source_warehouse": forms.Select(attrs={"class": "form-select form-select-sm"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_active=True)
        self.fields["product"].required = False
        self.fields["source_warehouse"].queryset = Warehouse.objects.filter(
            is_active=True).select_related("factory")
        self.fields["source_warehouse"].required = False


WorkOrderMaterialFormSet = inlineformset_factory(
    WorkOrder, WorkOrderMaterial, form=WorkOrderMaterialForm,
    extra=2, can_delete=True, min_num=0, validate_min=False,
)

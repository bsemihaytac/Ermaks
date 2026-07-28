from django import forms
from django.forms import inlineformset_factory

from products.models import Product
from warehouses.models import Warehouse
from workorders.models import WorkOrder

from .models import MaterialRequest, MaterialRequestLine


class MaterialRequestForm(forms.ModelForm):
    class Meta:
        model = MaterialRequest
        fields = ["request_date", "factory", "warehouse", "work_order", "description"]
        widgets = {
            "request_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["work_order"].required = False
        if user is not None:
            facs = user.accessible_factories()
            self.fields["factory"].queryset = facs.filter(is_active=True)
            self.fields["warehouse"].queryset = Warehouse.objects.filter(
                factory__in=facs, is_active=True).select_related("factory")
            self.fields["work_order"].queryset = WorkOrder.objects.filter(
                factory__in=facs).select_related("product")
        for name, field in self.fields.items():
            if name in ("factory", "warehouse", "work_order"):
                field.widget.attrs.setdefault("class", "form-select")
            else:
                field.widget.attrs.setdefault("class", "form-control")
        self.fields["request_date"].input_formats = ["%Y-%m-%d"]


class MaterialRequestLineForm(forms.ModelForm):
    class Meta:
        model = MaterialRequestLine
        fields = ["product", "requested_quantity", "unit", "description"]
        widgets = {
            "product": forms.Select(attrs={"class": "form-select form-select-sm"}),
            "requested_quantity": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.001"}),
            "unit": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "adet"}),
            "description": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_active=True)
        self.fields["product"].required = False


MaterialRequestLineFormSet = inlineformset_factory(
    MaterialRequest, MaterialRequestLine, form=MaterialRequestLineForm,
    extra=2, can_delete=True, min_num=0, validate_min=False,
)

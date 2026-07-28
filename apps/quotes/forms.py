from django import forms
from django.forms import inlineformset_factory

from accounts.models import User
from products.models import Product

from .models import Quote, QuoteLine


class QuoteForm(forms.ModelForm):
    class Meta:
        model = Quote
        fields = [
            "customer", "salesperson", "currency", "quote_date", "valid_until",
            "delivery_time", "discount", "tax_rate", "description", "notes", "status",
        ]
        widgets = {
            "quote_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "valid_until": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 2}),
            "notes": forms.Textarea(attrs={"rows": 3, "placeholder": "PDF'in NOT bölümünde görünür (her satır ayrı yazılır)"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Teklif veren = "teklif veren" işaretli aktif kullanıcılar
        self.fields["salesperson"].queryset = User.objects.filter(
            is_salesperson=True, is_active=True).order_by("first_name", "last_name", "username")
        self.fields["salesperson"].empty_label = "— Teklif veren seçin —"
        for name, field in self.fields.items():
            if name in ("customer", "status", "salesperson", "currency"):
                field.widget.attrs.setdefault("class", "form-select")
            else:
                field.widget.attrs.setdefault("class", "form-control")
        # Tarih alanlari icin dogru format
        for dname in ("quote_date", "valid_until"):
            self.fields[dname].input_formats = ["%Y-%m-%d"]


class QuoteLineForm(forms.ModelForm):
    class Meta:
        model = QuoteLine
        fields = ["product", "description", "quantity", "unit", "unit_price"]
        widgets = {
            "product": forms.Select(attrs={"class": "form-select form-select-sm line-product"}),
            "description": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
            "quantity": forms.NumberInput(attrs={"class": "form-control form-control-sm line-qty", "step": "0.001"}),
            "unit": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "adet"}),
            "unit_price": forms.NumberInput(attrs={"class": "form-control form-control-sm line-price", "step": "0.01"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_active=True)
        self.fields["product"].required = False
        self.fields["description"].required = False


QuoteLineFormSet = inlineformset_factory(
    Quote, QuoteLine, form=QuoteLineForm,
    extra=1, can_delete=True, min_num=0, validate_min=False,
)

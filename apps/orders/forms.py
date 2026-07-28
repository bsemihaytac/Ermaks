from django import forms
from django.forms import inlineformset_factory

from products.models import Product
from quotes.models import Quote, QuoteStatus

from .models import Order, OrderLine


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["number", "source_quote", "customer", "order_date", "deadline",
                  "delivery_address", "description", "status"]
        widgets = {
            "number": forms.TextInput(attrs={
                "placeholder": "Müşteri verdiyse yazın; boş bırakılırsa Teklif No kullanılır"
            }),
            "order_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "deadline": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "delivery_address": forms.Textarea(attrs={"rows": 2}),
            "description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Teklif No açılır listesi (yalnız ONAYLANMIŞ teklifler)
        self.fields["source_quote"].label = "Teklif No"
        self.fields["source_quote"].queryset = Quote.objects.filter(
            status=QuoteStatus.APPROVED
        ).select_related("customer")
        self.fields["source_quote"].empty_label = "— Onaylı teklif seçin (opsiyonel) —"
        self.fields["customer"].required = False  # teklif seçilince otomatik dolar
        self.fields["number"].help_text = (
            "Müşteri kendi sipariş numarasını verdiyse yazın. "
            "Boş bırakırsanız Teklif No sipariş no olarak kullanılır."
        )
        for name, field in self.fields.items():
            if name in ("customer", "status", "source_quote"):
                field.widget.attrs.setdefault("class", "form-select")
            else:
                field.widget.attrs.setdefault("class", "form-control")
        for dname in ("order_date", "deadline"):
            self.fields[dname].input_formats = ["%Y-%m-%d"]

    def clean(self):
        cleaned = super().clean()
        # Teklif seçildiyse müşteri otomatik teklifin müşterisi olsun
        sq = cleaned.get("source_quote")
        if sq and not cleaned.get("customer"):
            cleaned["customer"] = sq.customer
        if not cleaned.get("customer"):
            self.add_error("customer", "Müşteri seçin veya bir teklif seçin.")
        return cleaned


class OrderLineForm(forms.ModelForm):
    class Meta:
        model = OrderLine
        fields = ["product", "description", "quantity", "unit", "completed_quantity", "deadline"]
        widgets = {
            "product": forms.Select(attrs={"class": "form-select form-select-sm"}),
            "description": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
            "quantity": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.001"}),
            "unit": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "adet"}),
            "completed_quantity": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.001"}),
            "deadline": forms.DateInput(attrs={"type": "date", "class": "form-control form-control-sm"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_active=True)
        self.fields["product"].required = False
        self.fields["deadline"].input_formats = ["%Y-%m-%d"]


OrderLineFormSet = inlineformset_factory(
    Order, OrderLine, form=OrderLineForm,
    extra=3, can_delete=True, min_num=0, validate_min=False,
)

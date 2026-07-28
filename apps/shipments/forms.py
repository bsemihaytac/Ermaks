from django import forms

from warehouses.models import Warehouse

from .models import Shipment


class ShipmentForm(forms.ModelForm):
    class Meta:
        model = Shipment
        fields = ["ship_date", "warehouse", "vehicle_plate", "driver",
                  "waybill_number", "description"]
        widgets = {
            "ship_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["warehouse"].queryset = Warehouse.objects.filter(
                factory__in=user.accessible_factories(), is_active=True
            ).select_related("factory")
        for name, field in self.fields.items():
            field.widget.attrs.setdefault(
                "class", "form-select" if name == "warehouse" else "form-control")
        self.fields["ship_date"].input_formats = ["%Y-%m-%d"]

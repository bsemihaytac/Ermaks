from django import forms

from .models import Machine, MaintenanceRecord


class MachineForm(forms.ModelForm):
    class Meta:
        model = Machine
        fields = ["name", "code", "factory", "machine_type", "brand", "model",
                  "serial_number", "capacity", "status", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["factory"].queryset = user.accessible_factories().filter(is_active=True)
        for name, field in self.fields.items():
            if name in ("factory", "machine_type", "status"):
                field.widget.attrs.setdefault("class", "form-select")
            else:
                field.widget.attrs.setdefault("class", "form-control")


class MaintenanceForm(forms.ModelForm):
    class Meta:
        model = MaintenanceRecord
        fields = ["record_type", "date", "description", "performed_by",
                  "completion_date", "is_done"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "completion_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name == "is_done":
                field.widget.attrs.setdefault("class", "form-check-input")
            elif name == "record_type":
                field.widget.attrs.setdefault("class", "form-select")
            else:
                field.widget.attrs.setdefault("class", "form-control")
        for dname in ("date", "completion_date"):
            self.fields[dname].input_formats = ["%Y-%m-%d"]

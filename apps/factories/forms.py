from django import forms

from .models import Factory


class FactoryForm(forms.ModelForm):
    class Meta:
        model = Factory
        fields = ["name", "code", "address", "authorized_person", "phone", "is_active"]
        widgets = {
            "address": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = "form-check-input" if name == "is_active" else "form-control"
            field.widget.attrs.setdefault("class", css)

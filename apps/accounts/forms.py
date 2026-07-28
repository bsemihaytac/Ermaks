"""Kullanici formlari."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class BootstrapAuthForm(AuthenticationForm):
    """Bootstrap sinifli giris formu."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-control form-control-lg", "placeholder": "Kullanıcı adı", "autofocus": True}
        )
        self.fields["password"].widget.attrs.update(
            {"class": "form-control form-control-lg", "placeholder": "Parola"}
        )

    error_messages = {
        "invalid_login": "Kullanıcı adı veya parola hatalı.",
        "inactive": "Bu hesap pasif durumda.",
    }


class UserCreateForm(UserCreationForm):
    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
            "role",
            "factories",
            "is_active",
        ]
        widgets = {"factories": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name == "factories":
                continue
            css = "form-check-input" if name == "is_active" else "form-control"
            field.widget.attrs.setdefault("class", css)


class UserUpdateForm(forms.ModelForm):
    """Parola degistirmeden kullanici bilgilerini gunceller."""

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
            "role",
            "factories",
            "is_active",
        ]
        widgets = {"factories": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name == "factories":
                continue
            css = "form-check-input" if name == "is_active" else "form-control"
            field.widget.attrs.setdefault("class", css)

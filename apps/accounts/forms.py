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


_PERSON_FIELDS = [
    "username", "first_name", "last_name", "email", "phone", "title",
    "role", "is_salesperson", "factories", "is_active",
]
_CHECKBOXES = ("is_active", "is_salesperson")


def _style_person_fields(form):
    for name, field in form.fields.items():
        if name == "factories":
            continue
        css = "form-check-input" if name in _CHECKBOXES else "form-control"
        field.widget.attrs.setdefault("class", css)


class UserCreateForm(UserCreationForm):
    """Personel ekler. Parola boş bırakılırsa kişi giriş yapamaz
    (yalnızca kayıt/teklif veren olarak durur)."""

    class Meta:
        model = User
        fields = _PERSON_FIELDS
        widgets = {"factories": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].required = False
        self.fields["password2"].required = False
        self.fields["password1"].help_text = (
            "Boş bırakılırsa bu kişi giriş yapamaz (yalnızca kayıt/teklif veren olur).")
        _style_person_fields(self)

    def save(self, commit=True):
        # Parola opsiyonel: varsa ayarla, yoksa girişi kapat.
        user = forms.ModelForm.save(self, commit=False)
        pw = self.cleaned_data.get("password1")
        if pw:
            user.set_password(pw)
        else:
            user.set_unusable_password()
        if commit:
            user.save()
        return user


class UserUpdateForm(forms.ModelForm):
    """Parola degistirmeden personel bilgilerini gunceller."""

    class Meta:
        model = User
        fields = _PERSON_FIELDS
        widgets = {"factories": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_person_fields(self)

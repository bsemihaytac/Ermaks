"""Kullanici giris/cikis ve kullanici yonetimi goruntuleri."""
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from core.utils import log_action
from core.models import AuditLog

from .decorators import manager_required
from .forms import BootstrapAuthForm, UserCreateForm, UserUpdateForm
from .models import User


class AppLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = BootstrapAuthForm
    redirect_authenticated_user = True


def logout_view(request):
    logout(request)
    messages.info(request, "Oturumunuz kapatıldı.")
    return redirect("accounts:login")


@manager_required
def user_list(request):
    q = request.GET.get("q", "").strip()
    users = User.objects.all().order_by("username")
    if q:
        users = users.filter(
            Q(username__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(email__icontains=q)
        )
    return render(request, "accounts/user_list.html", {"users": users, "q": q})


@manager_required
def user_create(request):
    if request.method == "POST":
        form = UserCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            form.save_m2m()
            log_action(AuditLog.ACTION_CREATE, user)
            messages.success(request, "Kullanıcı oluşturuldu.")
            return redirect("accounts:user_list")
    else:
        form = UserCreateForm()
    return render(
        request,
        "accounts/user_form.html",
        {"form": form, "title": "Yeni Kullanıcı"},
    )


@manager_required
def user_update(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = UserUpdateForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            log_action(AuditLog.ACTION_UPDATE, user)
            messages.success(request, "Kullanıcı güncellendi.")
            return redirect("accounts:user_list")
    else:
        form = UserUpdateForm(instance=user)
    return render(
        request,
        "accounts/user_form.html",
        {"form": form, "title": f"Kullanıcı: {user}"},
    )


@manager_required
def user_delete(request, pk):
    """Kullanıcıyı siler (pasife alır). Yalnızca yönetici; kendini silemez."""
    user = get_object_or_404(User, pk=pk)
    if user.pk == request.user.pk:
        messages.error(request, "Kendi hesabınızı silemezsiniz.")
        return redirect("accounts:user_list")
    if request.method == "POST":
        user.is_active = False
        user.save(update_fields=["is_active"])
        log_action(AuditLog.ACTION_DELETE, user)
        messages.warning(request, f"{user} silindi (pasife alındı, artık giriş yapamaz).")
        return redirect("accounts:user_list")
    return render(
        request,
        "confirm_delete.html",
        {"object": user, "title": "Kullanıcıyı Sil", "cancel_url": "accounts:user_list",
         "message": "Kullanıcı pasife alınacak ve artık giriş yapamayacak. Kayıtları korunur."},
    )


@login_required
def profile(request):
    return render(request, "accounts/profile.html", {"object": request.user})

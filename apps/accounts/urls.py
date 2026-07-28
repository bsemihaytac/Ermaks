from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("giris/", views.AppLoginView.as_view(), name="login"),
    path("cikis/", views.logout_view, name="logout"),
    path("profil/", views.profile, name="profile"),
    path("kullanicilar/", views.user_list, name="user_list"),
    path("kullanicilar/csv/", views.user_export_csv, name="user_export_csv"),
    path("kullanicilar/yeni/", views.user_create, name="user_create"),
    path("kullanicilar/<int:pk>/duzenle/", views.user_update, name="user_update"),
    path("kullanicilar/<int:pk>/sil/", views.user_delete, name="user_delete"),
    path("roller/", views.role_permissions, name="role_permissions"),
]

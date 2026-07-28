from django.urls import path

from . import views

app_name = "machines"

urlpatterns = [
    path("", views.machine_list, name="list"),
    path("yeni/", views.machine_create, name="create"),
    path("<int:pk>/", views.machine_detail, name="detail"),
    path("<int:pk>/duzenle/", views.machine_update, name="update"),
    path("<int:pk>/sil/", views.machine_delete, name="delete"),
    path("<int:pk>/durum/<str:status>/", views.machine_set_status, name="set_status"),
    path("<int:pk>/bakim-ekle/", views.maintenance_add, name="maintenance_add"),
    path("<int:pk>/bakim/<int:rec_id>/tamamla/", views.maintenance_close, name="maintenance_close"),
]

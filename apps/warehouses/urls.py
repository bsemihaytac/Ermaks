from django.urls import path

from . import views

app_name = "warehouses"

urlpatterns = [
    path("", views.warehouse_list, name="list"),
    path("yeni/", views.warehouse_create, name="create"),
    path("<int:pk>/", views.warehouse_detail, name="detail"),
    path("<int:pk>/duzenle/", views.warehouse_update, name="update"),
    path("<int:pk>/sil/", views.warehouse_delete, name="delete"),
]

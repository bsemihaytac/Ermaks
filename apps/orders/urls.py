from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.order_list, name="list"),
    path("disari-aktar/liste/", views.export_orders_list, name="export_list"),
    path("yeni/", views.order_create, name="create"),
    path("<int:pk>/", views.order_detail, name="detail"),
    path("<int:pk>/duzenle/", views.order_update, name="update"),
    path("<int:pk>/sil/", views.order_delete, name="delete"),
    path("<int:pk>/durum/<str:status>/", views.order_set_status, name="set_status"),
]

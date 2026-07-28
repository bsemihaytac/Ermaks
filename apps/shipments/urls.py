from django.urls import path

from . import views

app_name = "shipments"

urlpatterns = [
    path("", views.shipment_list, name="list"),
    path("excel/", views.export_shipments_list, name="export_list"),
    path("olustur/<int:order_pk>/", views.shipment_create, name="create"),
    path("<int:pk>/", views.shipment_detail, name="detail"),
    path("<int:pk>/duzenle/", views.shipment_update, name="update"),
    path("<int:pk>/sil/", views.shipment_delete, name="delete"),
    path("<int:pk>/sevk-et/", views.shipment_post, name="post"),
]

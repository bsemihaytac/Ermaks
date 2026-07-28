from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("", views.movement_list, name="list"),
    path("durum/", views.stock_list, name="stock_list"),
    path("giris/", views.stock_in, name="stock_in"),
    path("cikis/", views.stock_out, name="stock_out"),
    path("transfer/", views.stock_transfer, name="transfer"),
    path("sayim/", views.stock_adjust, name="adjust"),
]

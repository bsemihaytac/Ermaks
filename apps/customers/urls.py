from django.urls import path

from . import views

app_name = "customers"

urlpatterns = [
    path("", views.customer_list, name="list"),
    path("disari-aktar/liste/", views.export_customers_list, name="export_list"),
    path("yeni/", views.customer_create, name="create"),
    path("<int:pk>/", views.customer_detail, name="detail"),
    path("<int:pk>/duzenle/", views.customer_update, name="update"),
    path("<int:pk>/sil/", views.customer_delete, name="delete"),
]

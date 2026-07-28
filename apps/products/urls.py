from django.urls import path

from . import views

app_name = "products"

urlpatterns = [
    path("", views.product_list, name="list"),
    path("yeni/", views.product_create, name="create"),
    path("kategoriler/", views.category_list, name="category_list"),
    path("<int:pk>/", views.product_detail, name="detail"),
    path("<int:pk>/duzenle/", views.product_update, name="update"),
    path("<int:pk>/sil/", views.product_delete, name="delete"),
]

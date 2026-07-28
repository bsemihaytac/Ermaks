from django.urls import path

from . import views

app_name = "factories"

urlpatterns = [
    path("", views.factory_list, name="list"),
    path("yeni/", views.factory_create, name="create"),
    path("<int:pk>/", views.factory_detail, name="detail"),
    path("<int:pk>/duzenle/", views.factory_update, name="update"),
    path("<int:pk>/sil/", views.factory_delete, name="delete"),
]

from django.urls import path

from . import views

app_name = "employees"

urlpatterns = [
    path("", views.employee_list, name="list"),
    path("<int:pk>/duzenle/", views.employee_update, name="update"),
    path("<int:pk>/sil/", views.employee_delete, name="delete"),
]

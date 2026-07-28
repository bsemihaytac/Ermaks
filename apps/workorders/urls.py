from django.urls import path

from . import views

app_name = "workorders"

urlpatterns = [
    path("", views.workorder_list, name="list"),
    path("yeni/", views.workorder_create, name="create"),
    path("<int:pk>/", views.workorder_detail, name="detail"),
    path("<int:pk>/duzenle/", views.workorder_update, name="update"),
    path("<int:pk>/sil/", views.workorder_delete, name="delete"),
    path("<int:pk>/durum/<str:status>/", views.workorder_set_status, name="set_status"),
    path("<int:pk>/miktar/", views.workorder_set_quantity, name="set_quantity"),
]

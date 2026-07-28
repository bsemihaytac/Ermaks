from django.urls import path

from . import views

app_name = "materialrequests"

urlpatterns = [
    path("", views.request_list, name="list"),
    path("yeni/", views.request_create, name="create"),
    path("<int:pk>/", views.request_detail, name="detail"),
    path("<int:pk>/duzenle/", views.request_update, name="update"),
    path("<int:pk>/sil/", views.request_delete, name="delete"),
    path("<int:pk>/durum/<str:status>/", views.request_set_status, name="set_status"),
    path("<int:pk>/karsila/", views.request_fulfill, name="fulfill"),
]

from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("islem-gecmisi/", views.audit_log_list, name="audit_log"),
]

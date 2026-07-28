from django.urls import path

from . import views

app_name = "backups"

urlpatterns = [
    path("", views.backup_index, name="index"),
    path("al/", views.backup_create, name="create"),
    path("indir/<str:name>/", views.backup_download, name="download"),
    path("sil/<str:name>/", views.backup_delete, name="delete"),
    path("geri-yukle/<str:name>/", views.backup_restore, name="restore"),
]

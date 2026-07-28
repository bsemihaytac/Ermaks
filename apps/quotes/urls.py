from django.urls import path

from . import views

app_name = "quotes"

urlpatterns = [
    path("", views.quote_list, name="list"),
    path("disari-aktar/liste/", views.export_quotes_list, name="export_list"),
    path("disari-aktar/performans/", views.export_performance, name="export_performance"),
    path("disari-aktar/aylik/", views.export_monthly, name="export_monthly"),
    path("yeni/", views.quote_create, name="create"),
    path("<int:pk>/", views.quote_detail, name="detail"),
    path("<int:pk>/duzenle/", views.quote_update, name="update"),
    path("<int:pk>/sil/", views.quote_delete, name="delete"),
    path("<int:pk>/durum/<str:status>/", views.quote_set_status, name="set_status"),
    path("<int:pk>/pdf/", views.quote_pdf, name="pdf"),
    path("<int:pk>/siparise-donustur/", views.quote_convert, name="convert"),
]

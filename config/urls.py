from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("yonetim/", admin.site.urls),
    path("", include("core.urls")),
    path("hesap/", include("accounts.urls")),
    path("fabrikalar/", include("factories.urls")),
    path("depolar/", include("warehouses.urls")),
    path("urunler/", include("products.urls")),
    path("stok/", include("inventory.urls")),
    path("musteriler/", include("customers.urls")),
    path("calisanlar/", include("employees.urls")),
    path("teklifler/", include("quotes.urls")),
    path("siparisler/", include("orders.urls")),
    path("makineler/", include("machines.urls")),
    path("is-emirleri/", include("workorders.urls")),
    path("malzeme-talepleri/", include("materialrequests.urls")),
    path("sevkiyatlar/", include("shipments.urls")),
    path("raporlar/", include("reports.urls")),
    path("yedekleme/", include("backups.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

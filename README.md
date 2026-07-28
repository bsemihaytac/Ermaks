# ERMAKS ERP — Basit Üretim ve Stok Takip Sistemi

Birden fazla fabrikada kullanılabilen, web tabanlı, sade bir üretim ve stok
takip sistemidir. **Finans, muhasebe, fatura, cari hesap modülü içermez.**

- **Backend:** Python / Django 5
- **Veritabanı:** PostgreSQL (yerel testte SQLite)
- **Arayüz:** Bootstrap 5, Türkçe
- **Kurulum:** Docker

## Geliştirme Durumu (Aşamalar)

| Aşama | Kapsam | Durum |
|-------|--------|-------|
| **1** | Kullanıcı girişi, fabrika, depo, ürün kartları, stok giriş/çıkış/transfer/sayım | ✅ Tamamlandı |
| **2** | Müşteri, teklif (PDF çıktı, siparişe dönüştürme), sipariş yönetimi | ✅ Tamamlandı |
| 3 | Makine, iş emri, malzeme talebi, üretim–stok bağlantısı | ⏳ Sırada |
| 4 | Sevkiyat, raporlar, PDF/Excel, yedekleme, işlem geçmişi | ⏳ Planlandı |

## Hızlı Başlangıç (Docker)

```bash
cp .env.example .env      # değerleri düzenleyin (özellikle SECRET_KEY)
docker compose up --build
```

Uygulama: http://localhost:8000
İlk açılışta demo veri ve yönetici otomatik oluşturulur.

## Yerel Geliştirme (Docker'sız, SQLite)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo       # demo veri + admin
python manage.py runserver
```

`.env` dosyasında `DATABASE_URL` tanımlı **değilse** otomatik olarak SQLite
(`db.sqlite3`) kullanılır. PostgreSQL için `.env` içinde `DATABASE_URL` verin.

## Demo Kullanıcılar

| Kullanıcı | Parola | Rol |
|-----------|--------|-----|
| `admin` | `admin123` | Yönetici (tüm fabrikalar) |
| `fabrika1` | `ermaks123` | Fabrika Sorumlusu |
| `depo1` | `ermaks123` | Depo Personeli |
| `uretim1` | `ermaks123` | Üretim Personeli |

## Roller ve Yetkiler

- **Yönetici:** Tüm fabrikalar, kullanıcı/ürün/tanım yönetimi, raporlar, ayarlar.
- **Fabrika Sorumlusu:** Yalnız kendi fabrikası; iş emri, malzeme talebi, stok işlemleri.
- **Depo Personeli:** Stok giriş/çıkış, transfer, malzeme talepleri.
- **Üretim Personeli:** Kendi iş emirleri, üretim miktarı girişi.

Kullanıcılar yalnızca **yetkili oldukları fabrikaları** görür.

## Proje Yapısı

```
config/            Django ayarları, kök URL
apps/
  core/            Temel modeller, numaralandırma, işlem geçmişi, dosya ekleri, dashboard
  accounts/        Kullanıcı ve yetki sistemi
  factories/       Fabrika yönetimi
  warehouses/      Depo yönetimi
  products/        Ürün / malzeme kartları
  inventory/       Stok kalemleri ve stok hareketleri (giriş/çıkış/transfer/sayım)
  customers/       Müşteri kartları
  quotes/          Teklif yönetimi (PDF çıktı, siparişe dönüştürme)
  orders/          Sipariş yönetimi (satır bazlı tamamlanma takibi)
templates/         Bootstrap 5 arayüz şablonları (Türkçe)
static/            CSS ve statik dosyalar
```

## Önemli İş Kuralları

- **Stok eksiye düşmez.** Yetersiz stokta çıkış/transfer engellenir (`inventory/services.py`).
- **Otomatik belge numarası:** Yıllık sıfırlanır (örn. `STK-2026-0001`).
- **Yumuşak silme:** Kayıtlar tamamen silinmez; "silindi" olarak işaretlenir.
- **İşlem geçmişi:** Önemli işlemler kullanıcı/tarih ile kayıt altına alınır.

## Yönetim Paneli

Django yönetim paneli: http://localhost:8000/yonetim/ (yönetici hesabıyla)

## Testler

Uygulamalar `apps/` altında olduğundan test komutu uygulama etiketiyle çalıştırılır:

```bash
python manage.py test inventory quotes orders
```

19 test: stok kuralları (eksiye düşmeme, transfer, sayım, numara), fabrika
yetkilendirmesi, teklif hesaplamaları (KDV/indirim/PDF) ve sipariş tamamlanma/gecikme.

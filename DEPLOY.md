# ERMAKS ERP — Bulut Sunucuya Kurulum (İnternete Açık, Otomatik HTTPS)

Bu kılavuz sistemi bir **bulut sunucuda** (Ubuntu) çalıştırıp, kendi **alan adınla** (ör. `erp.firmaniz.com`) ve **otomatik HTTPS** ile internetten erişilebilir hale getirir. Sertifikayı Caddy otomatik alır — elle uğraşmazsın.

Yığın: **Docker** (PostgreSQL veritabanı + Django/gunicorn uygulama + Caddy ters proxy).

---

## 0. İhtiyaç listesi
- Bir **alan adı** (domain) — ör. `firmaniz.com`; alt alan adı `erp.firmaniz.com` yeter.
- Bir **bulut sunucu (VPS)** — Ubuntu 22.04/24.04, en az 1 vCPU / 2 GB RAM.
  (DigitalOcean, Hetzner, AWS Lightsail, Vultr, Türk sağlayıcılar vb.)
- Sunucunun **genel IP adresi**.

---

## 1. Alan adını sunucuya yönlendir (DNS)
Domain panelinde bir **A kaydı** ekle:

| Tür | Ad          | Değer (IP)        |
|-----|-------------|-------------------|
| A   | erp         | SUNUCU_IP_ADRESİ  |

Böylece `erp.firmaniz.com` → sunucunun IP'sine gider. (Yayılması birkaç dakika–saat sürebilir.)

---

## 2. Sunucuya Docker kur
Sunucuya SSH ile bağlan ve şunları çalıştır:

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# oturumu kapatıp yeniden bağlan (grup değişikliği için)
```

Kontrol:
```bash
docker version && docker compose version
```

---

## 3. Projeyi sunucuya kopyala
En pratiği git ile (bkz. depoyu bir yere yükledikten sonra):
```bash
git clone <depo-adresin> ermaks-erp
cd ermaks-erp
```
Git kullanmıyorsan, proje klasörünü `scp`/`rsync` ile sunucuya at.

---

## 4. Ortam dosyasını (.env) hazırla
Örnek şablonu kopyala ve **kendi değerlerinle** doldur:
```bash
cp .env.prod.example .env
nano .env
```

Doldurulacak kritik alanlar:
- `SECRET_KEY` — kendine özel uzun rastgele anahtar üret:
  ```bash
  docker compose -f docker-compose.prod.yml run --rm web python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
  ```
  Çıkan değeri `.env` içine yapıştır.
- `DEBUG=False` (üretimde kesinlikle böyle kalmalı)
- `ALLOWED_HOSTS=erp.firmaniz.com`
- `CSRF_TRUSTED_ORIGINS=https://erp.firmaniz.com`
- `DOMAIN=erp.firmaniz.com`
- `ACME_EMAIL=bilgi@firmaniz.com` (sertifika bildirimleri için)
- `POSTGRES_PASSWORD=...` — **güçlü** bir parola

> `.env` dosyası sırları içerir; git'e girmez (`.gitignore` engelliyor).

---

## 5. Güvenlik duvarı (portlar)
80 ve 443 dışarıya açık olmalı:
```bash
sudo ufw allow OpenSSH
sudo ufw allow 80
sudo ufw allow 443
sudo ufw enable
```

---

## 6. Başlat 🚀
```bash
docker compose -f docker-compose.prod.yml up -d --build
```

Açılışta otomatik olarak:
- PostgreSQL hazırlanır,
- veritabanı **migrasyonları** uygulanır,
- statik dosyalar toplanır,
- veritabanı boşsa demo veri + yönetici hesabı oluşturulur,
- Caddy `erp.firmaniz.com` için **Let's Encrypt sertifikasını otomatik** alır.

Birkaç dakika sonra tarayıcıdan **https://erp.firmaniz.com** açılır. 🎉

Durumu izlemek için:
```bash
docker compose -f docker-compose.prod.yml logs -f
```

---

## 7. İlk giriş — ÖNEMLİ
İlk kurulumda demo yönetici hesabı gelir: **admin / admin123**.
Giriş yapar yapmaz **parolayı değiştir** (Kullanıcılar → admin → düzenle) veya yeni bir yönetici açıp `admin`'i pasifleştir. Demo çalışan/ürün kayıtlarını da temizleyip kendi verinle başlayabilirsin.

---

## 8. HTTPS oturunca HSTS'i aç (opsiyonel ama önerilir)
Site sorunsuz `https://` ile açılıyorsa, tarayıcıların hep HTTPS kullanmasını zorla:
`.env` içinde:
```
SECURE_HSTS_SECONDS=31536000
```
Sonra yeniden başlat:
```bash
docker compose -f docker-compose.prod.yml up -d
```

---

## 9. Sonradan güncelleme yapmak (yeni özellik/düzeltme)
Kod ve veri ayrıdır; güncelleme **veriyi silmez**.
```bash
git pull                 # veya yeni dosyaları kopyala
docker compose -f docker-compose.prod.yml up -d --build
```
Açılışta migrasyonlar otomatik uygulanır, veritabanı/medya/yedekler kalıcı disklerde durur.

---

## 10. Otomatik günlük yedek
Sunucuda bir cron görevi ekle (her gece 02:00):
```bash
crontab -e
```
Sona ekle (yolun projeye göre düzelt):
```
0 2 * * * cd /home/USER/ermaks-erp && docker compose -f docker-compose.prod.yml exec -T web python manage.py backup_db >> /var/log/ermaks-backup.log 2>&1
```
Yedekler `backups` kalıcı diskinde tutulur, 15 günden eski olanlar otomatik silinir. Web arayüzündeki **Yedekleme** sayfasından da elle yedek alıp indirebilirsin.

---

## 11. Yararlı komutlar
```bash
# Servisleri durdur
docker compose -f docker-compose.prod.yml down

# Sadece uygulamayı yeniden başlat
docker compose -f docker-compose.prod.yml restart web

# Yönetici komutu çalıştır (ör. yeni süper kullanıcı)
docker compose -f docker-compose.prod.yml exec web python manage.py createsuperuser

# Logları izle
docker compose -f docker-compose.prod.yml logs -f web
docker compose -f docker-compose.prod.yml logs -f caddy
```

---

## Sorun giderme
- **Sertifika alınamıyor:** DNS A kaydı doğru IP'ye gidiyor mu? 80/443 açık mı? `docker compose ... logs caddy` bak.
- **400 Bad Request:** `ALLOWED_HOSTS` alan adını içermiyor. `.env`'i düzelt, `up -d`.
- **CSRF hatası (form gönderiminde):** `CSRF_TRUSTED_ORIGINS=https://alanadin` ayarlı mı?
- **Statik/tasarım bozuk:** Konteyner açılışında `collectstatic` çalışır; `logs web` ile hata var mı bak.

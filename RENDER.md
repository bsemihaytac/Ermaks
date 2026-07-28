# ERMAKS ERP — Render.com'da ÜCRETSİZ Demo Yayını

Bu kılavuz sistemi **ücretsiz** olarak internete açık bir demo haline getirir.
Sana `https://ermaks-erp.onrender.com` gibi bir adres verir. Kredi kartı gerekmez.

> **Demo notu:** Ücretsiz katmanda uygulama boştayken uyur (ilk açılış ~1 dakika)
> ve kalıcı disk yoktur → yüklenen dosyalar/yedekler ara sıra sıfırlanır.
> Bu demo için sorundur değildir. Gerçek yayında (1 ay sonra) `DEPLOY.md`'deki
> sağlam kuruluma geçilir; veriler kalıcı olur.

---

## Adım 1 — Projeyi GitHub'a koy (ücretsiz)
Render, kodu bir GitHub deposundan alır. Depo zaten yerelde hazır (git kuruldu).

1. [github.com](https://github.com) hesabın yoksa ücretsiz aç.
2. Sağ üstten **New repository** → ad: `ermaks-erp` → **Private** seç → **Create**.
   (Kod özel kalsın; zaten `.env`/sırlar git'e girmiyor.)
3. GitHub sana komutları gösterir. Proje klasöründe şunları çalıştır:

```bash
git remote add origin https://github.com/KULLANICI_ADIN/ermaks-erp.git
git push -u origin main
```

(İlk push'ta GitHub kullanıcı adı/parola yerine **kişisel erişim jetonu** ister;
GitHub → Settings → Developer settings → Personal access tokens ile oluşturabilirsin.
Alternatif: [GitHub Desktop](https://desktop.github.com) uygulamasıyla tıklayarak yükle.)

---

## Adım 2 — Render'da yayınla
1. [render.com](https://render.com) → **GitHub ile üye ol** (ücretsiz).
2. Panelde **New +** → **Blueprint**.
3. GitHub deponu (`ermaks-erp`) seç. Render, depodaki **`render.yaml`** dosyasını
   otomatik okur ve şunları kurar:
   - **web servisi** (uygulama, Docker ile),
   - **ücretsiz PostgreSQL** veritabanı,
   - `SECRET_KEY` ve `DATABASE_URL`'i otomatik bağlar.
4. **Apply / Create** de. İlk kurulum **~5–10 dakika** sürer (Docker imajı derlenir).

Açılışta otomatik olarak: veritabanı migrasyonları, statik dosya toplama ve
demo veri + yönetici hesabı oluşturulur.

---

## Adım 3 — Aç ve giriş yap
- Render'ın verdiği adrese git (ör. `https://ermaks-erp.onrender.com`).
- İlk açılış birkaç saniye uyanma bekletebilir.
- Giriş: **admin / admin123**
  (Demo bile olsa parolayı Kullanıcılar sayfasından değiştirmen iyi olur.)

---

## Güncelleme yapmak (demo sırasında)
Kodda değişiklik olunca:
```bash
git add -A
git commit -m "değişiklik açıklaması"
git push
```
Render push'u görünce otomatik yeniden yayınlar.

---

## Sık sorunlar
- **Sayfa geç açılıyor:** Ücretsiz katman uykudan uyanıyor (~1 dk). Normaldir.
- **Build hatası:** Render → servis → **Logs** sekmesine bak.
- **`runtime: docker` tanınmazsa:** eski Render sürümlerinde `env: docker` yazılır;
  `render.yaml`'da `runtime` → `env` olarak değiştirip tekrar dene.
- **Veri kayboldu:** Ücretsiz katmanda beklenen durumdur (kalıcı disk yok).
  Gerçek yayında `DEPLOY.md` ile kalıcı kuruluma geçilir.

#!/bin/sh
set -e

# PostgreSQL hazir olana kadar bekle
if [ -n "$POSTGRES_HOST" ]; then
  echo "PostgreSQL bekleniyor ($POSTGRES_HOST)..."
  until pg_isready -h "$POSTGRES_HOST" -p "${POSTGRES_PORT:-5432}" >/dev/null 2>&1; do
    sleep 1
  done
  echo "PostgreSQL hazir."
fi

echo "Veritabani migrasyonlari uygulaniyor..."
python manage.py migrate --noinput

echo "Statik dosyalar toplaniyor..."
python manage.py collectstatic --noinput || true

# Ilk kurulumda yonetici + demo veri olustur (yalniz veri yoksa)
python manage.py seed_demo --if-empty || true

exec "$@"

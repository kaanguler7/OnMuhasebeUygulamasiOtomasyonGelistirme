# On Muhasebe AI Backend

FastAPI tabanli API, OCR/LLM extraction pipeline ve MySQL 3NF veri modeli.

## Kurulum

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .[dev]
```

## Ortam Degiskenleri

Temel ayarlar:

```powershell
ONMUHASEBE_DATABASE_URL=mysql+pymysql://root:root@127.0.0.1:3306/onmuhasebe
ONMUHASEBE_BOOTSTRAP_SCHEMA=false
```

## Migration

```powershell
alembic upgrade head
python -c "from app.seed import seed_existing_schema; seed_existing_schema()"
```

## Calistirma

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Hedeflenen 3NF Noktalari

- Durum ve kod bilgileri lookup tablolarinda tutulur.
- Belge, dosya, sayfa, OCR sonucu ve kalemler ayrik tablolardadir.
- Odemeler ile borc/alacak hareketleri `payment_allocations` ile iliskilidir.
- Ham OCR ve LLM JSON ciktilari islemsel ana veri yerine iz kaydi olarak tutulur.

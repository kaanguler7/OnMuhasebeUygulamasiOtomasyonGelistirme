# On Muhasebe Yapay Zeka

`FastAPI + React` tabanli, OCR ve LLM destekli on muhasebe otomasyonu MVP iskeleti.

## Klasorler

- `backend/`: API, 3NF veri modeli, belge isleme hatti ve migration dosyalari
- `frontend/`: React tek sayfa uygulamasi
- `scripts/`: gereksinim dokumani uretim betikleri
- `deliverables/`: uretilen teslim dosyalari
- `docs/`: proje belgeleri

## Backend Kurulumu

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .[dev]
```

`.env` dosyasini `backend/.env.example` uzerinden olusturun. Varsayilan veritabani baglantisi MySQL 8.0 icindir:

```powershell
ONMUHASEBE_DATABASE_URL=mysql+pymysql://root:root@127.0.0.1:3306/onmuhasebe
ONMUHASEBE_BOOTSTRAP_SCHEMA=false
```

## Veritabani Kurulumu

MySQL veritabanini olusturduktan sonra Alembic migration calistirin:

```powershell
cd backend
alembic upgrade head
python -c "from app.seed import seed_existing_schema; seed_existing_schema()"
```

Yerel hizli deneme icin migration yerine ORM bootstrap kullanmak isterseniz:

```powershell
$env:ONMUHASEBE_BOOTSTRAP_SCHEMA="true"
```

## Backend Calistirma

```powershell
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Varsayilan demo kullanicisi:

- E-posta: `admin@example.com`
- Sifre: `Admin123!`

## Frontend Calistirma

```powershell
cd frontend
npm install
npm run dev
```

## Gelistirme Notlari

- Veri modeli MySQL 8.0, InnoDB ve 3NF hedefiyle normalize edilmistir.
- Serbest metin durum alanlari yerine lookup tablolari kullanilir.
- Dosyalar veritabaninda BLOB olarak tutulmaz; sadece metadata saklanir.
- Ham OCR ve LLM ciktilari audit ve yeniden isleme amaciyla ayri tablolarda tutulur.

## Testler

```powershell
cd backend
pytest -q
```

## Gereksinim Dokumani

PDF cikti uretmek icin:

```powershell
cd backend
python ..\scripts\generate_requirements_pdf.py
```

Cikti konumu:

- `deliverables/OnMuhasebe_AI_Gereksinim_Sartnamesi_v1.pdf`

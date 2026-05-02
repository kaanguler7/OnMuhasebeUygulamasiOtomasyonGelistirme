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

`.env` dosyasini `backend/.env.example` uzerinden olusturun. Repo icine canli deneme icin hazir bir `backend/.env` de eklendi; varsayilan olarak SQLite + otomatik schema bootstrap kullanir. OpenAI ile gercek fis/fatura extraction yapmak icin en az API anahtarini doldurmaniz gerekir:

```powershell
ONMUHASEBE_SECRET_KEY=<uzun-rastgele-bir-gizli-anahtar>
ONMUHASEBE_DATABASE_URL=sqlite:///./dev.db
ONMUHASEBE_BOOTSTRAP_SCHEMA=true
ONMUHASEBE_OCR_PROVIDER=openai_vision
ONMUHASEBE_LLM_PROVIDER=openai
ONMUHASEBE_OPENAI_API_KEY=<openai-api-key>
ONMUHASEBE_OPENAI_MODEL=gpt-4o-mini
```

## Veritabani Kurulumu

MySQL kullanmak isterseniz Docker ile MySQL ve Redis ayaga kaldirmak icin:

```powershell
docker compose up -d mysql redis
```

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

## Gercek Fis Extraction Akisi

1. `backend/.env` icindeki `ONMUHASEBE_OPENAI_API_KEY` alanina anahtarinizi yazin.
2. Backend'i `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` ile calistirin.
3. Frontend'i `npm run dev` ile calistirin.
4. `Ayarlar` ekraninda `OCR=OpenAI Vision` ve `LLM=OpenAI` secili oldugunu kontrol edin.
5. JPEG, JPG veya PNG formatinda fis/fatura yukleyin.

Notlar:

- OpenAI provider secili ama API anahtari bos ise belge isleme acik hata ile durur; sessizce mock moda dusmez.
- PDF belgelerde OpenAI Vision yerine Mistral OCR veya PaddleOCR yolu gerekir. Gorsel fis/fatura yuklemeleri icin kutudan ciktigi gibi OpenAI akisi hazirdir.
- Frontend `frontend/.env` ile dogrudan `http://127.0.0.1:8000/api` adresine baglanir; mock fallback kapali gelir.

## Frontend Calistirma

```powershell
cd frontend
npm install
npm run dev
```

API kapaliyken mock veriyle calismak isterseniz `frontend/.env` icine su satiri ekleyin:

```powershell
VITE_ENABLE_API_FALLBACKS=true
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

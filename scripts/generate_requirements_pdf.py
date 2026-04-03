from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import ListFlowable, ListItem, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer


OUTPUT_PATH = Path(__file__).resolve().parents[1] / "deliverables" / "OnMuhasebe_AI_Gereksinim_Sartnamesi_v1.pdf"


def register_fonts() -> tuple[str, str]:
    candidates = [
        (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")),
        (Path("C:/Windows/Fonts/calibri.ttf"), Path("C:/Windows/Fonts/calibrib.ttf")),
    ]
    for regular, bold in candidates:
        if regular.exists() and bold.exists():
            pdfmetrics.registerFont(TTFont("AppRegular", str(regular)))
            pdfmetrics.registerFont(TTFont("AppBold", str(bold)))
            return "AppRegular", "AppBold"
    return "Helvetica", "Helvetica-Bold"


def build_story() -> list:
    regular, bold = register_fonts()
    styles = getSampleStyleSheet()
    styles["BodyText"].fontName = regular
    styles["Title"].fontName = bold
    styles["Heading1"].fontName = bold
    styles["Heading2"].fontName = bold
    styles["BodyText"].leading = 16
    bullet_style = ParagraphStyle(
        "BulletStyle",
        parent=styles["BodyText"],
        fontName=regular,
        leftIndent=18,
        bulletIndent=0,
        spaceAfter=4,
    )
    mono_style = ParagraphStyle(
        "MonoStyle",
        parent=styles["BodyText"],
        fontName=regular,
        fontSize=9,
        leading=11,
        backColor=colors.HexColor("#f5f1e8"),
        borderPadding=10,
        borderRadius=8,
    )

    def heading(text: str, level: int = 1):
        return Paragraph(text, styles[f"Heading{level}"])

    def bullets(items: list[str]):
        return ListFlowable(
            [ListItem(Paragraph(item, bullet_style)) for item in items],
            bulletType="bullet",
            start="circle",
        )

    story = [
        Spacer(1, 24),
        Paragraph("On Muhasebe AI Gereksinim Sartnamesi", styles["Title"]),
        Spacer(1, 12),
        Paragraph("Surum 1.0 - 2 Mart 2026", styles["BodyText"]),
        Spacer(1, 12),
        Paragraph(
            "Bu dokuman, OCR ve LLM destekli on muhasebe otomasyonu MVP urunu icin kapsam, gereksinimler, tasarim kararlarini ve ekran beklentilerini tanimlar.",
            styles["BodyText"],
        ),
        PageBreak(),
        heading("1. Amac ve Kapsam"),
        Paragraph(
            "Sistem; fis, fatura ve irsaliye belgelerini PDF veya gorsel olarak alip bunlardan on muhasebe alanlarini cikaran, cari takibi yapan, dusuk guvenli kayitlari manuel review akisina dusuren ve ic bildirim mailleri gonderen tek firma odakli bir web uygulamasidir.",
            styles["BodyText"],
        ),
        Spacer(1, 10),
        bullets(
            [
                "Desteklenen belgeler: fis, fatura, irsaliye.",
                "Desteklenen dosya tipleri: PDF, PNG, JPG, JPEG.",
                "MVP kapsaminda tek firma, admin ve operator rolleri bulunur.",
                "Resmi muhasebe, e-Fatura/GIB entegrasyonlari ve cok firma yapisi kapsam disindadir.",
            ]
        ),
        Spacer(1, 16),
        heading("2. OCR ve LLM Kararlari"),
        bullets(
            [
                "Ana OCR stratejisi: PaddleOCR. Fallback OCR stratejisi: Mistral OCR 2.",
                "Ana LLM stratejisi: Mistral Small 3.2. Gelistirme fallback modeli: heuristic/rule-based parser.",
                "Hibrit yaklasim kullanilir: OCR + kural tabanli dogrulama + LLM normalizasyonu + manuel review.",
                "Ham OCR ve LLM ciktilari izlenebilirlik icin saklanir; is kararlari normalize edilmis veri uzerinden verilir.",
            ]
        ),
        Spacer(1, 16),
        heading("3. Sistem Mimarisi"),
        Preformatted(
            "[React SPA]\n     |\n     v\n[FastAPI REST API]\n     |\n     +--> [PostgreSQL]\n     +--> [Object Storage]\n     +--> [Redis/Celery Worker]\n                 |\n                 +--> [OCR Provider: PaddleOCR or Mistral OCR 2]\n                 +--> [LLM Provider: Mistral Small 3.2]\n                 +--> [SMTP Provider]",
            mono_style,
        ),
        Spacer(1, 10),
        bullets(
            [
                "Backend: FastAPI, SQLAlchemy 2.x, Pydantic 2, JWT auth.",
                "Frontend: React, TypeScript, Vite, TanStack Query, React Hook Form.",
                "Background jobs: Celery + Redis; gelistirme modunda inline task dispatch desteklenir.",
                "Dosya saklama: lokal disk veya S3 uyumlu obje depolama.",
            ]
        ),
        PageBreak(),
        heading("4. Normalize Veritabani Tasarimi"),
        Paragraph(
            "Veri modeli 3NF odaklidir. Islemsel veri, referans veri, staging veri ve audit veri ayrik tutulur. Tekrarlayan alanlar ayri tablolara tasinir.",
            styles["BodyText"],
        ),
        Spacer(1, 10),
        bullets(
            [
                "Referans tablolar: roles, document_types, document_statuses, payment_statuses, currencies, notification_types, counterparty_types.",
                "Kimlik ve yetki: users, companies, company_users.",
                "Cari ana veri: counterparties, counterparty_addresses, counterparty_aliases.",
                "Belge cekirdegi: documents, document_files, document_pages, document_line_items.",
                "AI isleme: ocr_runs, ocr_page_results, extraction_runs, review_tasks, review_actions.",
                "Finansal hareketler: ar_ap_movements, payments, payment_allocations.",
                "Denetim ve bildirim: mail_templates, notification_events, audit_logs.",
            ]
        ),
        Spacer(1, 10),
        bullets(
            [
                "documents.fingerprint benzersiz olacak ve duplicate tespiti icin kullanilacak.",
                "counterparties(company_id, tax_id) kismi benzersizlik mantigi ile yonetilecek.",
                "Parasal alanlar numeric(18,2) seklinde tanimlanacak.",
                "Ham AI ciktilari ana veri kaynagi degil, yeniden isleme ve audit icindir.",
            ]
        ),
        PageBreak(),
        heading("5. Fonksiyonel Gereksinimler"),
        bullets(
            [
                "FR-01 Kullanici e-posta ve sifre ile giris yapabilmelidir.",
                "FR-02 Sistem admin ve operator rollerini desteklemelidir.",
                "FR-03 Kullanici PDF, PNG, JPG ve JPEG belge yukleyebilmelidir.",
                "FR-04 Sistem dosya tipi, boyutu ve hash bilgisini dogrulamalidir.",
                "FR-05 Sistem belgeyi arka planda OCR islemine almalidir.",
                "FR-06 Sistem belge turunu fis, fatura veya irsaliye olarak siniflandirmalidir.",
                "FR-07 Sistem belge no, tarih, satici, vergi no, ara toplam, KDV ve genel toplam alanlarini cikarmalidir.",
                "FR-08 Sistem extraction sonucu icin guven skoru uretmelidir.",
                "FR-09 Dusuk guvenli veya tutarsiz kayitlar manuel inceleme kuyru guna dusmelidir.",
                "FR-10 Sistem mevcut cariler arasinda otomatik eslestirme yapmalidir.",
                "FR-11 Eslestirme yoksa yeni cari taslagi olusturmalidir.",
                "FR-12 Onaylanan belge icin borc/alacak hareketi olusturulmalidir.",
                "FR-13 Sistem mukerrer belge yuklemelerini uyarmalidir.",
                "FR-14 Belge listesi tarih, durum, belge tipi ve cari bazinda filtrelenebilmelidir.",
                "FR-15 Belge detayinda orijinal belge, OCR metni ve extraction alanlari birlikte goruntulenebilmelidir.",
                "FR-16 Operator manuel duzeltme yapip belgeyi onaylayabilmelidir.",
                "FR-17 Isleme hatalarinda ve review gereksiniminde otomatik ic bildirim maili gonderilmelidir.",
                "FR-18 Tum kritik degisiklikler audit log olarak tutulmalidir.",
                "FR-19 Kullanici basarisiz veya dusuk guvenli belgeyi yeniden isleyebilmelidir.",
                "FR-20 Admin OCR, LLM ve SMTP ayarlarini yonetebilmelidir.",
            ]
        ),
        PageBreak(),
        heading("6. Fonksiyonel Olmayan Gereksinimler"),
        bullets(
            [
                "NFR-01 Tek sayfalik standart belge icin ortalama isleme suresi 30 saniye altinda olmalidir.",
                "NFR-02 Etiketli veri setinde cekirdek alan dogrulugu en az yuzde 85 hedeflemelidir.",
                "NFR-03 Basarisiz extraction belirgin hata kodu ile donmelidir.",
                "NFR-04 Sifreler guclu hash algoritmasi ile saklanmalidir.",
                "NFR-05 Dosya erisimleri yetki kontrollu olmalidir.",
                "NFR-06 Tum tarih-saat alanlari UTC saklanip arayuzde Turkiye saatine cevrilmelidir.",
                "NFR-07 Sistem provider abstraction ile bagimsizlastirilmalidir.",
                "NFR-08 Loglama ve is izleme mekanizmasi bulunmalidir.",
                "NFR-09 Uygulama masaustu ve mobilde kullanilabilir olmalidir.",
                "NFR-10 Ham OCR/LLM ciktilari source-of-truth olmamalidir.",
            ]
        ),
        Spacer(1, 16),
        heading("7. Veri Gereksinimleri"),
        bullets(
            [
                "DR-01 Kullanici, sirket, cari, belge ve hareket verileri ayri mantiksal kumelerde tutulmalidir.",
                "DR-02 Belge ust verisi ile belge dosyasi ayrilmalidir.",
                "DR-03 Sayfa bazli OCR sonuclari belge cekirdeginden ayri tutulmalidir.",
                "DR-04 Ham AI ciktilari ile normalize edilmis veri ayrilmalidir.",
                "DR-05 Tum parasal alanlar sabit hassasiyetli sayisal tiplerle saklanmalidir.",
                "DR-06 Fingerprint alani mukerrer tespiti icin saklanmalidir.",
                "DR-07 Cari ile odeme iliskisi coktancoga tahsis tablosu ile modellenmelidir.",
                "DR-08 Referans veriler kod tablolarinda tutulmalidir.",
                "DR-09 Tum kritik kullanici islemleri audit log ile izlenmelidir.",
                "DR-10 En az bir etiketli test veri seti ile model basarimi olculmelidir.",
            ]
        ),
        PageBreak(),
        heading("8. Kullanici Gereksinimleri"),
        bullets(
            [
                "UR-01 Admin sistem ayarlarini, kullanicilari ve entegrasyon anahtarlarini yonetebilmelidir.",
                "UR-02 Operator belge yukleme, inceleme, duzeltme ve onay islemlerini yapabilmelidir.",
                "UR-03 Kullanici yukledigi belgenin islenme durumunu gorebilmelidir.",
                "UR-04 Kullanici belge ve cari bazinda arama yapabilmelidir.",
                "UR-05 Sistem hangi alanin neden supheli isaretlendigini acik gostermelidir.",
                "UR-06 Yanlis extraction duzeltmeleri kayit altina alinmalidir.",
            ]
        ),
        Spacer(1, 16),
        heading("9. Kullanici Arayuzu Gereksinimleri"),
        bullets(
            [
                "UIR-01 Giris ekraninda e-posta, sifre ve giris butonu olmalidir.",
                "UIR-02 Dashboard bekleyen review, hata ve gunluk belge sayilarini gostermelidir.",
                "UIR-03 Belge yukleme ekrani surukle-birak ve coklu dosya yuklemeyi desteklemelidir.",
                "UIR-04 Belge listesi filtre paneli ve tablo gorunumu icermelidir.",
                "UIR-05 Belge detay ekraninda solda belge onizleme, ortada OCR, sagda duzenleme formu olmalidir.",
                "UIR-06 Cari detay ekraninda bilgi karti, acik hareketler ve belge listesi birlikte sunulmalidir.",
                "UIR-07 Ayarlar ekrani firma, OCR/LLM ve SMTP sekmelerini gostermelidir.",
                "UIR-08 Hata ve uyari mesajlari acik ve islem odakli dil kullanmalidir.",
            ]
        ),
        PageBreak(),
        heading("10. Wireframe Mockuplar"),
        Preformatted(
            "+--------------------------------------------------+\n|              ON MUHASEBE AI SISTEMI              |\n|--------------------------------------------------|\n| E-posta     [_______________________________]    |\n| Sifre       [_______________________________]    |\n|                                                  |\n|              [ Sisteme Giris ]                   |\n+--------------------------------------------------+",
            mono_style,
        ),
        Spacer(1, 12),
        Preformatted(
            "+--------------------------------------------------------------+\n| Logo | Dashboard | Belgeler | Cariler | Ayarlar | Cikis      |\n|--------------------------------------------------------------|\n| [Bekleyen Review: 12] [Hata: 3] [Bugun Yuklenen: 24]         |\n|--------------------------------------------------------------|\n| Son Belgeler                          | Hizli Yukleme        |\n| - Fatura #A123  Needs Review          | [ Dosya Sec ]        |\n| - Fis #987     Approved               | [ Yukle ]            |\n+--------------------------------------------------------------+",
            mono_style,
        ),
        Spacer(1, 12),
        Preformatted(
            "+-------------------+-------------------+----------------------+\n| Belge Onizleme    | OCR Metni         | Cikarilan Alanlar    |\n| PDF/Gorsel        | ham metin akisi   | Belge Tipi [_____]   |\n| goruntusu         |                   | Tarih      [_____]   |\n|                   |                   | Belge No   [_____]   |\n|                   |                   | Cari       [_____]   |\n|                   |                   | Toplam     [_____]   |\n|                   |                   | KDV        [_____]   |\n|                   |                   | [Onayla] [Reddet]    |\n+-------------------+-------------------+----------------------+",
            mono_style,
        ),
        PageBreak(),
        heading("11. Test Senaryolari ve Kabul Kriterleri"),
        bullets(
            [
                "TC-01 Tek sayfalik PDF yuklenmeli ve basariyla islenmelidir.",
                "TC-02 JPG fis belge tipi dogru siniflandirilmalidir.",
                "TC-03 Cok sayfali PDF icin sayfa bazli OCR sonucu olusmalidir.",
                "TC-04 Eksik tarih veya toplam iceren belge review kuyruguna dusmelidir.",
                "TC-05 KDV ve toplam uyusmayan belge otomatik onay almamalidir.",
                "TC-06 Ayni fingerprint ile ikinci yuklemede duplicate uyarisina dusmelidir.",
                "TC-07 OCR basarisiz oldugunda belge failed durumuna gecmeli ve mail tetiklenmelidir.",
                "TC-08 Cari vergi no ile eslesiyorsa yeni cari acilmamalidir.",
                "TC-09 Manuel duzeltme sonrasi belge approved olup hareket kaydi olusmalidir.",
                "TC-10 Yetkisiz kullanici belge detayina erisememelidir.",
                "AC-01 Cekirdek alan dogrulugu yuzde 85+ hedefini karsilamalidir.",
                "AC-02 Dusuk guvenli belgelerin tamami review akisina dusmelidir.",
                "AC-03 Kullanici tek ekranda belge, OCR ve AI alanlarini gorebilmelidir.",
                "AC-04 Cari hareketleri belge bazinda izlenebilir olmalidir.",
            ]
        ),
        Spacer(1, 16),
        heading("12. Kaynakca"),
        bullets(
            [
                "OpenAI API pricing - https://platform.openai.com/pricing",
                "Google Gemini API pricing - https://ai.google.dev/gemini-api/docs/pricing",
                "Mistral Small 3.2 docs - https://docs.mistral.ai/models/mistral-small-3-2-25-06",
                "Mistral OCR 2 docs - https://docs.mistral.ai/models/ocr-2-25-05",
                "DeepSeek pricing - https://api-docs.deepseek.com/quick_start/pricing/",
                "Google Document AI pricing - https://cloud.google.com/document-ai/pricing",
                "Tesseract OCR repository - https://github.com/tesseract-ocr/tesseract",
                "PaddleOCR repository - https://github.com/PaddlePaddle/PaddleOCR",
            ]
        ),
    ]
    return story


def generate_pdf() -> Path:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(OUTPUT_PATH),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )
    document.build(build_story())
    return OUTPUT_PATH


if __name__ == "__main__":
    output = generate_pdf()
    print(f"PDF generated at: {output}")


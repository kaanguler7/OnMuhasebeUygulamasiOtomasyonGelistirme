from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
)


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
        Paragraph("Ön Muhasebe AI Gereksinim Şartnamesi", styles["Title"]),
        Spacer(1, 12),
        Paragraph("Sürüm 1.0 - 2 Mart 2026", styles["BodyText"]),
        Spacer(1, 12),
        Paragraph(
            "Bu doküman, OCR ve LLM destekli ön muhasebe otomasyonu MVP ürünü için kapsam, gereksinimler, tasarım kararları ve ekran beklentilerini tanımlar.",
            styles["BodyText"],
        ),
        PageBreak(),
        heading("1. Amaç ve Kapsam"),
        Paragraph(
            "Sistem; fiş, fatura ve irsaliye belgelerini PDF veya görsel olarak alıp bunlardan ön muhasebe alanlarını çıkaran, cari takibi yapan, düşük güvenli kayıtları manuel inceleme akışına düşüren ve iç bildirim mailleri gönderen tek firma odaklı bir web uygulamasıdır.",
            styles["BodyText"],
        ),
        Spacer(1, 10),
        bullets(
            [
                "Desteklenen belgeler: fiş, fatura, irsaliye.",
                "Desteklenen dosya tipleri: PDF, PNG, JPG, JPEG.",
                "MVP kapsamında tek firma, admin ve operatör rolleri bulunur.",
                "Resmi muhasebe, e-Fatura/GİB entegrasyonları ve çok firma yapısı kapsam dışındadır.",
            ]
        ),
        Spacer(1, 16),
        heading("2. OCR ve LLM Kararları"),
        bullets(
            [
                "Ana OCR stratejisi: PaddleOCR. Fallback OCR stratejisi: Mistral OCR 2.",
                "Ana LLM stratejisi: Mistral Small 3.2. Geliştirme fallback modeli: heuristic/rule-based parser.",
                "Hibrit yaklaşım kullanılır: OCR + kural tabanlı doğrulama + LLM normalizasyonu + manuel inceleme.",
                "Ham OCR ve LLM çıktıları izlenebilirlik için saklanır; iş kararları normalize edilmiş veri üzerinden verilir.",
            ]
        ),
        Spacer(1, 16),
        heading("3. Sistem Mimarisi"),
        Preformatted(
            "[React SPA]\n     |\n     v\n[FastAPI REST API]\n     |\n     +--> [MySQL]\n     +--> [Object Storage]\n     +--> [Redis/Celery Worker]\n                 |\n                 +--> [OCR Provider: PaddleOCR or Mistral OCR 2]\n                 +--> [LLM Provider: Mistral Small 3.2]\n                 +--> [SMTP Provider]",
            mono_style,
        ),
        Spacer(1, 10),
        bullets(
            [
                "Backend: FastAPI, SQLAlchemy 2.x, Pydantic 2, JWT auth.",
                "Frontend: React, TypeScript, Vite, TanStack Query, React Hook Form.",
                "Background jobs: Celery + Redis; geliştirme modunda inline task dispatch desteklenir.",
                "Dosya saklama: lokal disk veya S3 uyumlu obje depolama.",
            ]
        ),
        PageBreak(),
        heading("4. Normalize Veritabanı Tasarımı"),
        Paragraph(
            "Veri modeli 3NF odaklıdır. İşlemsel veri, referans veri, staging veri ve audit veri ayrık tutulur. Tekrarlayan alanlar ayrı tablolara taşınır.",
            styles["BodyText"],
        ),
        Spacer(1, 10),
        bullets(
            [
                "Referans tablolar: roles, document_types, document_statuses, payment_statuses, currencies, notification_types, counterparty_types.",
                "Kimlik ve yetki: users, companies, company_users.",
                "Cari ana veri: counterparties, counterparty_addresses, counterparty_aliases.",
                "Belge çekirdeği: documents, document_files, document_pages, document_line_items.",
                "AI işleme: ocr_runs, ocr_page_results, extraction_runs, review_tasks, review_actions.",
                "Finansal hareketler: ar_ap_movements, payments, payment_allocations.",
                "Denetim ve bildirim: mail_templates, notification_events, audit_logs.",
            ]
        ),
        Spacer(1, 10),
        bullets(
            [
                "documents.fingerprint benzersiz olacak ve duplicate tespiti için kullanılacak.",
                "counterparties(company_id, tax_id) kısmi benzersizlik mantığı ile yönetilecek.",
                "Parasal alanlar numeric(18,2) şeklinde tanımlanacak.",
                "Ham AI çıktıları ana veri kaynağı değil, yeniden işleme ve audit içindir.",
            ]
        ),
        PageBreak(),
        heading("5. Fonksiyonel Gereksinimler"),
        bullets(
            [
                "FR-01 Kullanıcı e-posta ve şifre ile giriş yapabilmelidir.",
                "FR-02 Sistem admin ve operatör rollerini desteklemelidir.",
                "FR-03 Kullanıcı PDF, PNG, JPG ve JPEG belge yükleyebilmelidir.",
                "FR-04 Sistem dosya tipi, boyutu ve hash bilgisini doğrulamalıdır.",
                "FR-05 Sistem belgeyi arka planda OCR işlemine almalıdır.",
                "FR-06 Sistem belge türünü fiş, fatura veya irsaliye olarak sınıflandırmalıdır.",
                "FR-07 Sistem belge no, tarih, satıcı, vergi no, ara toplam, KDV ve genel toplam alanlarını çıkarmalıdır.",
                "FR-08 Sistem extraction sonucu için güven skoru üretmelidir.",
                "FR-09 Düşük güvenli veya tutarsız kayıtlar manuel inceleme kuyruğuna düşmelidir.",
                "FR-10 Sistem mevcut cariler arasında otomatik eşleştirme yapmalıdır.",
                "FR-11 Eşleştirme yoksa yeni cari taslağı oluşturmalıdır.",
                "FR-12 Onaylanan belge için borç/alacak hareketi oluşturulmalıdır.",
                "FR-13 Sistem mükerrer belge yüklemelerini uyarmalıdır.",
                "FR-14 Belge listesi tarih, durum, belge tipi ve cari bazında filtrelenebilmelidir.",
                "FR-15 Belge detayında orijinal belge, OCR metni ve extraction alanları birlikte görüntülenebilmelidir.",
                "FR-16 Operatör manuel düzeltme yapıp belgeyi onaylayabilmelidir.",
                "FR-17 İşleme hatalarında ve inceleme gereksiniminde otomatik iç bildirim maili gönderilmelidir.",
                "FR-18 Tüm kritik değişiklikler audit log olarak tutulmalıdır.",
                "FR-19 Kullanıcı başarısız veya düşük güvenli belgeyi yeniden işleyebilmelidir.",
                "FR-20 Admin OCR, LLM ve SMTP ayarlarını yönetebilmelidir.",
            ]
        ),
        PageBreak(),
        heading("6. Fonksiyonel Olmayan Gereksinimler"),
        bullets(
            [
                "NFR-01 Tek sayfalık standart belge için ortalama işleme süresi 30 saniye altında olmalıdır.",
                "NFR-02 Etiketli veri setinde çekirdek alan doğruluğu en az yüzde 85 hedeflemelidir.",
                "NFR-03 Başarısız extraction belirgin hata kodu ile dönmelidir.",
                "NFR-04 Şifreler güçlü hash algoritması ile saklanmalıdır.",
                "NFR-05 Dosya erişimleri yetki kontrollü olmalıdır.",
                "NFR-06 Tüm tarih-saat alanları UTC saklanıp arayüzde Türkiye saatine çevrilmelidir.",
                "NFR-07 Sistem provider abstraction ile bağımsızlaştırılmalıdır.",
                "NFR-08 Loglama ve iş izleme mekanizması bulunmalıdır.",
                "NFR-09 Uygulama masaüstü ve mobilde kullanılabilir olmalıdır.",
                "NFR-10 Ham OCR/LLM çıktıları source-of-truth olmamalıdır.",
            ]
        ),
        Spacer(1, 16),
        heading("7. Veri Gereksinimleri"),
        bullets(
            [
                "DR-01 Kullanıcı, şirket, cari, belge ve hareket verileri ayrı mantıksal kümelerde tutulmalıdır.",
                "DR-02 Belge üst verisi ile belge dosyası ayrılmalıdır.",
                "DR-03 Sayfa bazlı OCR sonuçları belge çekirdeğinden ayrı tutulmalıdır.",
                "DR-04 Ham AI çıktıları ile normalize edilmiş veri ayrılmalıdır.",
                "DR-05 Tüm parasal alanlar sabit hassasiyetli sayısal tiplerle saklanmalıdır.",
                "DR-06 Fingerprint alanı mükerrer tespiti için saklanmalıdır.",
                "DR-07 Cari ile ödeme ilişkisi çoktan çoğa tahsis tablosu ile modellenmelidir.",
                "DR-08 Referans veriler kod tablolarında tutulmalıdır.",
                "DR-09 Tüm kritik kullanıcı işlemleri audit log ile izlenmelidir.",
                "DR-10 En az bir etiketli test veri seti ile model başarımı ölçülmelidir.",
            ]
        ),
        PageBreak(),
        heading("8. Kullanıcı Gereksinimleri"),
        bullets(
            [
                "UR-01 Admin sistem ayarlarını, kullanıcıları ve entegrasyon anahtarlarını yönetebilmelidir.",
                "UR-02 Operatör belge yükleme, inceleme, düzeltme ve onay işlemlerini yapabilmelidir.",
                "UR-03 Kullanıcı yüklediği belgenin işlenme durumunu görebilmelidir.",
                "UR-04 Kullanıcı belge ve cari bazında arama yapabilmelidir.",
                "UR-05 Sistem hangi alanın neden şüpheli işaretlendiğini açık göstermelidir.",
                "UR-06 Yanlış extraction düzeltmeleri kayıt altına alınmalıdır.",
            ]
        ),
        Spacer(1, 16),
        heading("9. Kullanıcı Arayüzü Gereksinimleri"),
        bullets(
            [
                "UIR-01 Giriş ekranında e-posta, şifre ve giriş butonu olmalıdır.",
                "UIR-02 Dashboard bekleyen inceleme, hata ve günlük belge sayılarını göstermelidir.",
                "UIR-03 Belge yükleme ekranı sürükle-bırak ve çoklu dosya yüklemeyi desteklemelidir.",
                "UIR-04 Belge listesi filtre paneli ve tablo görünümü içermelidir.",
                "UIR-05 Belge detay ekranında solda belge önizleme, ortada OCR, sağda düzenleme formu olmalıdır.",
                "UIR-06 Cari detay ekranında bilgi kartı, açık hareketler ve belge listesi birlikte sunulmalıdır.",
                "UIR-07 Ayarlar ekranı firma, OCR/LLM ve SMTP sekmelerini göstermelidir.",
                "UIR-08 Hata ve uyarı mesajları açık ve işlem odaklı dil kullanmalıdır.",
            ]
        ),
        PageBreak(),
        heading("10. Wireframe Mockuplar"),
        Preformatted(
            "+--------------------------------------------------+\n|              ÖN MUHASEBE AI SİSTEMİ              |\n|--------------------------------------------------|\n| E-posta     [_______________________________]    |\n| Şifre       [_______________________________]    |\n|                                                  |\n|              [ Sisteme Giriş ]                   |\n+--------------------------------------------------+",
            mono_style,
        ),
        Spacer(1, 12),
        Preformatted(
            "+--------------------------------------------------------------+\n| Logo | Dashboard | Belgeler | Cariler | Ayarlar | Çıkış      |\n|--------------------------------------------------------------|\n| [Bekleyen İnceleme: 12] [Hata: 3] [Bugün Yüklenen: 24]       |\n|--------------------------------------------------------------|\n| Son Belgeler                          | Hızlı Yükleme        |\n| - Fatura #A123  İnceleme Bekliyor     | [ Dosya Seç ]        |\n| - Fiş #987     Onaylandı              | [ Yükle ]            |\n+--------------------------------------------------------------+",
            mono_style,
        ),
        Spacer(1, 12),
        Preformatted(
            "+-------------------+-------------------+----------------------+\n| Belge Önizleme    | OCR Metni         | Çıkarılan Alanlar    |\n| PDF/Görsel        | ham metin akışı   | Belge Tipi [_____]   |\n| görüntüsü         |                   | Tarih      [_____]   |\n|                   |                   | Belge No   [_____]   |\n|                   |                   | Cari       [_____]   |\n|                   |                   | Toplam     [_____]   |\n|                   |                   | KDV        [_____]   |\n|                   |                   | [Onayla] [Reddet]    |\n+-------------------+-------------------+----------------------+",
            mono_style,
        ),
        PageBreak(),
        heading("11. Test Senaryoları ve Kabul Kriterleri"),
        bullets(
            [
                "TC-01 Tek sayfalık PDF yüklenmeli ve başarıyla işlenmelidir.",
                "TC-02 JPG fiş belge tipi doğru sınıflandırılmalıdır.",
                "TC-03 Çok sayfalı PDF için sayfa bazlı OCR sonucu oluşmalıdır.",
                "TC-04 Eksik tarih veya toplam içeren belge inceleme kuyruğuna düşmelidir.",
                "TC-05 KDV ve toplam uyuşmayan belge otomatik onay almamalıdır.",
                "TC-06 Aynı fingerprint ile ikinci yüklemede duplicate uyarısına düşmelidir.",
                "TC-07 OCR başarısız olduğunda belge failed durumuna geçmeli ve mail tetiklenmelidir.",
                "TC-08 Cari vergi no ile eşleşiyorsa yeni cari açılmamalıdır.",
                "TC-09 Manuel düzeltme sonrası belge approved olup hareket kaydı oluşmalıdır.",
                "TC-10 Yetkisiz kullanıcı belge detayına erişememelidir.",
                "AC-01 Çekirdek alan doğruluğu yüzde 85+ hedefini karşılamalıdır.",
                "AC-02 Düşük güvenli belgelerin tamamı inceleme akışına düşmelidir.",
                "AC-03 Kullanıcı tek ekranda belge, OCR ve AI alanlarını görebilmelidir.",
                "AC-04 Cari hareketleri belge bazında izlenebilir olmalıdır.",
            ]
        ),
        Spacer(1, 16),
        heading("12. Kaynakça"),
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

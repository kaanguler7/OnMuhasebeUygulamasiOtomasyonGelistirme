from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate


OUTPUT_PATH = (
    Path(r"C:\Users\User\Desktop\OnMuhasebeProjeBelgeleri")
    / "OnMuhasebe_AI_Proje_Teklifi_MVP_v1.pdf"
)


def register_fonts() -> tuple[str, str]:
    candidates = [
        (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")),
        (Path("C:/Windows/Fonts/calibri.ttf"), Path("C:/Windows/Fonts/calibrib.ttf")),
        (Path("C:/Windows/Fonts/DejaVuSans.ttf"), Path("C:/Windows/Fonts/DejaVuSans-Bold.ttf")),
    ]
    for regular, bold in candidates:
        if regular.exists() and bold.exists():
            pdfmetrics.registerFont(TTFont("ProposalRegular", str(regular)))
            pdfmetrics.registerFont(TTFont("ProposalBold", str(bold)))
            return "ProposalRegular", "ProposalBold"
    return "Helvetica", "Helvetica-Bold"


def build_story() -> list:
    regular, bold = register_fonts()
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ProposalTitle",
        parent=styles["Title"],
        fontName=bold,
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#17343a"),
        spaceAfter=10,
    )
    subtitle_style = ParagraphStyle(
        "ProposalSubtitle",
        parent=styles["BodyText"],
        fontName=regular,
        fontSize=10.5,
        leading=14,
        textColor=colors.HexColor("#4f6166"),
        spaceAfter=14,
    )
    heading_style = ParagraphStyle(
        "ProposalHeading",
        parent=styles["Heading2"],
        fontName=bold,
        fontSize=11.5,
        leading=14,
        textColor=colors.HexColor("#17343a"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "ProposalBody",
        parent=styles["BodyText"],
        fontName=regular,
        fontSize=9.5,
        leading=13,
        alignment=TA_JUSTIFY,
        textColor=colors.HexColor("#1f2e33"),
        spaceAfter=5,
    )
    bullet_style = ParagraphStyle(
        "ProposalBullet",
        parent=body_style,
        leftIndent=14,
        firstLineIndent=0,
        spaceAfter=3,
    )

    def heading(text: str) -> Paragraph:
        return Paragraph(text, heading_style)

    def body(text: str) -> Paragraph:
        return Paragraph(text, body_style)

    def bullets(items: list[str]) -> ListFlowable:
        return ListFlowable(
            [ListItem(Paragraph(item, bullet_style)) for item in items],
            bulletType="bullet",
            leftIndent=14,
        )

    today = date(2026, 4, 3)

    story: list = [
        Paragraph("AI Destekli Ön Muhasebe Otomasyonu: Akıllı Belge İşleme Tabanlı İlk MVP", title_style),
        Paragraph(
            f"Proje teklifi - {today.strftime('%d.%m.%Y')}<br/>"
            "Bu belge, mevcut çalışan ilk MVP kapsamını merkeze alır; araştırma belgelerinde geçen ileri seviye "
            "Document AI yaklaşımlarını ise kısa gelecek vizyonu olarak konumlandırır.",
            subtitle_style,
        ),
        heading("Proje Başlığı ve Sektör"),
        body(
            "<b>Başlık:</b> AI Destekli Ön Muhasebe Otomasyonu: Akıllı Belge İşleme Tabanlı İlk MVP<br/>"
            "<b>Sektör:</b> Muhasebe, finansal operasyonlar ve KOBİ süreç otomasyonu"
        ),
        heading("Konu"),
        body(
            "Fiş, fatura ve irsaliye gibi finansal belgelerden OCR ve yapay zeka desteğiyle veri çıkaran; "
            "düşük güvenli sonuçları manuel incelemeye yönlendiren ve onaylanan belgeleri cari ile temel "
            "borç/alacak hareketlerine dönüştüren web tabanlı bir ön muhasebe otomasyonu geliştirmek."
        ),
        heading("Anahtar Kelimeler"),
        body("OCR, belge işleme, bilgi çıkarımı, LLM, human-in-the-loop, ön muhasebe, cari takibi, akıllı evrak işleme"),
        heading("Problem Tanımı / Proje Amacı"),
        body(
            "İşletmelerde fiş, fatura ve irsaliye girişleri çoğu zaman manuel yapılmaktadır. Bu durum zaman kaybına, "
            "operasyonel darboğaza, veri giriş hatalarına ve denetlenebilirliğin zayıflamasına yol açar. Ayrıca belgeler "
            "tek bir şablonda gelmediği için sabit kurallarla güvenilir veri çıkarımı yapmak zordur. Projenin amacı, "
            "bu belge akışını ilk aşamada yarı otonom hale getirerek veri giriş yükünü azaltmak, kritik alanları otomatik "
            "ayıklamak ve karar verilemeyen durumlarda insan onayıyla güvenli bir akış kurmaktır."
        ),
        heading("Hedefler"),
        bullets(
            [
                "PDF, PNG, JPG ve JPEG belgeleri sisteme yüklemek ve saklamak.",
                "OCR ile ham belge metnini elde etmek ve kritik alanları yapılandırılmış biçime dönüştürmek.",
                "Belge numarası, tarih, satıcı/vergi bilgisi, ara toplam, KDV ve genel toplam gibi alanları çıkarmak.",
                "Mükerrer belge tespiti için fingerprint mantığı uygulamak.",
                "Düşük güvenli veya tutarsız kayıtları manuel inceleme kuyruğuna düşürmek.",
                "Onaylanan belgeler için cari eşlemesi yapmak ve temel borç/alacak hareketi oluşturmak.",
                "Bildirim, ayar ve audit log yapısı ile süreci izlenebilir hale getirmek.",
            ]
        ),
        heading("Veri Seti / Public / Private Veri Seti"),
        body(
            "İlk MVP aşamasında özel veya sentetik örnek belgelerle ilerlemek uygundur. Gerçek işletme belgeleri kullanıldığında "
            "KVKK ve gizlilik gereklilikleri nedeniyle private veri yaklaşımı esas alınmalıdır. Karşılaştırma ve araştırma amacıyla "
            "SROIE, CORD ve FUNSD gibi public benchmark veri setleri referans alınabilir; ancak mevcut MVP bu veri setleri üzerinde "
            "eğitilmiş özel bir derin öğrenme modeli değil, modüler OCR + extraction akışı üzerine kuruludur."
        ),
        heading("Ortam"),
        body(
            "Windows tabanlı yerel geliştirme ortamı, Python 3.12, Node.js, yerel dosya depolama ve MySQL tabanlı veri modeli "
            "hedeflenmektedir. Arka plan işleme ihtiyacı için opsiyonel Redis/Celery kurgusu düşünülmüş, ancak ilk MVP inline "
            "çalışma modunu da destekleyecek şekilde hazırlanmıştır."
        ),
        heading("Araçlar"),
        body(
            "Git, Vite, Alembic, ReportLab, Swagger/FastAPI dokümantasyonu, tarayıcı geliştirici araçları ve temel komut satırı "
            "araçları geliştirme sürecinde kullanılmaktadır."
        ),
        heading("Yapay Zeka Yöntemi / Tekniği / Algoritması"),
        body(
            "Yaklaşım; OCR, kural tabanlı doğrulama ve normalizasyon, LLM tabanlı alan çıkarımı ve human-in-the-loop karar yapısını "
            "birleştirir. Bu nedenle proje, saf bir derin öğrenme ürünü olmaktan ziyade hibrit bir belge işleme sistemidir. "
            "Tutar tutarlılığı ve güven skoru gibi kontrollerle anomali yakalama desteklenir."
        ),
        heading("Proje Fikri"),
        body(
            "Bu proje, işletmelerin günlük ön muhasebe sürecinde karşılaştığı belge giriş yükünü azaltmak için tasarlanmış web tabanlı "
            "bir akıllı belge işleme çözümüdür. Kullanıcı sisteme giriş yaptıktan sonra fiş, fatura veya irsaliyeyi yükler; sistem "
            "belgeyi saklar, OCR ile ham metni çıkarır, ardından yapay zeka destekli ayrıştırma katmanıyla kritik muhasebe alanlarını "
            "oluşturur. Sonuç güvenliyse belge onaylanır, değilse manuel incelemeye yönlendirilir."
        ),
        body(
            "Mevcut ilk MVP; belge yükleme, OCR/LLM extraction, duplicate tespiti, manuel review, cari oluşturma/eşleme, temel "
            "borç-alacak hareketi, SMTP tabanlı bildirim ve audit log yeteneklerini içeren gerçek bir uygulama iskeletine sahiptir. "
            "Gelecek fazda LayoutLMv3, Donut veya benzeri düzen farkındalıklı modeller, gelişmiş görüntü ön işleme ve daha güçlü "
            "entegrasyonlar değerlendirilerek doğruluk ve otomasyon seviyesi artırılabilir."
        ),
        heading("Yazılması Gereken Yazılım"),
        body(
            "Yazılım; giriş ekranı, dashboard, belge yükleme ekranı, belge detay ve manuel inceleme ekranı, cari yönetimi, aktivite "
            "takibi ve ayarlar modüllerinden oluşan tam yığın bir web uygulaması olacaktır. Backend tarafında REST API, kimlik "
            "doğrulama, veri modeli, belge işleme servisleri ve bildirim mekanizması; frontend tarafında ise kullanıcıya süreci "
            "görselleştiren tek sayfa uygulama yer alacaktır."
        ),
        heading("Kullanılacak Teknolojiler"),
        body(
            "Python, FastAPI, SQLAlchemy, Pydantic, React, TypeScript, Vite, JWT tabanlı kimlik doğrulama, MySQL, yerel dosya "
            "saklama, ReportLab ve modüler OCR/LLM sağlayıcı soyutlaması kullanılacaktır. OCR tarafında mock, PaddleOCR, "
            "OpenAI Vision ve Mistral OCR benzeri seçenekler; extraction tarafında heuristic, OpenAI ve Mistral yaklaşımı "
            "gibi değiştirilebilir sağlayıcı mantığı öngörülmektedir."
        ),
        heading("İşletmeler İçin Faydaları"),
        bullets(
            [
                "Manuel veri giriş süresini azaltır.",
                "İnsan kaynaklı belge giriş hatalarını düşürür.",
                "Cari ve belge takibini daha izlenebilir hale getirir.",
                "Şüpheli kayıtları manuel onaya bırakarak güvenli otomasyon sağlar.",
                "Modüler yapı sayesinde yeni belge türleri ve servis sağlayıcıları için genişletilebilir bir temel sunar.",
            ]
        ),
        heading("Kullanım Örnekleri"),
        bullets(
            [
                "Tedarikçi faturalarının sisteme alınması ve cari borç kaydına dönüştürülmesi.",
                "Market veya gider fişlerinin hızlı şekilde masraf belgesi olarak işlenmesi.",
                "İrsaliye üzerindeki temel alanların okunup daha sonra kullanıcı onayına sunulması.",
                "Düşük güvenli OCR/AI sonuçlarının operatör tarafından düzeltilip onaylanması.",
            ]
        ),
        heading("Okunması Gereken Makaleler ve Kaynaklar"),
        body(
            "Akademik ve teknik altyapıyı güçlendirmek için aşağıdaki kaynakların incelenmesi önerilir. Özellikle ilk iki çalışma, "
            "gelecek fazda değerlendirilebilecek düzen farkındalıklı belge anlama modelleri açısından önemlidir."
        ),
        bullets(
            [
                '<link href="https://arxiv.org/abs/2204.08387">LayoutLMv3: Pre-training for Document AI with Unified Text and Image Masking</link>',
                '<link href="https://arxiv.org/abs/2111.15664">Donut: OCR-free Document Understanding Transformer</link>',
                '<link href="https://github.com/PaddlePaddle/PaddleOCR">PaddleOCR resmi GitHub deposu</link>',
            ]
        ),
        body(
            "Ek pratik inceleme için Medium, Analytics Vidhya ve GeeksforGeeks üzerindeki invoice OCR ve document AI örnekleri "
            "gözden geçirilebilir; ancak proje teklifinde esas teknik dayanak, mevcut MVP kod tabanı ile resmi paper ve proje "
            "kaynaklarının birleşimi olacaktır."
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
        title="On Muhasebe AI Proje Teklifi MVP",
        author="Codex",
    )
    document.build(build_story())
    return OUTPUT_PATH


if __name__ == "__main__":
    output = generate_pdf()
    print(f"PDF generated at: {output}")

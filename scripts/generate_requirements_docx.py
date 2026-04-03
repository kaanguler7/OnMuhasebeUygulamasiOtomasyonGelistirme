from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt


OUTPUT_PATH = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "AI_Destekli_On_Muhasebe_Otomasyonu_Gereksinimler_Listesi.docx"
)


def set_font(run, name: str, size: int, bold: bool = False) -> None:
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.font.bold = bold


def add_bullet(document: Document, text: str) -> None:
    paragraph = document.add_paragraph(style="List Bullet")
    run = paragraph.add_run(text)
    set_font(run, "Calibri", 11)
    paragraph.paragraph_format.space_after = Pt(2)


def add_section(document: Document, title: str, items: list[str]) -> None:
    heading = document.add_paragraph()
    heading_run = heading.add_run(title)
    set_font(heading_run, "Calibri", 12, bold=True)
    heading.paragraph_format.space_before = Pt(8)
    heading.paragraph_format.space_after = Pt(4)
    for item in items:
        add_bullet(document, item)


def generate_docx() -> Path:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    document = Document()
    section = document.sections[0]
    section.top_margin = Pt(42)
    section.bottom_margin = Pt(42)
    section.left_margin = Pt(48)
    section.right_margin = Pt(48)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run("AI Destekli Ön Muhasebe Otomasyonu Gereksinimler Listesi")
    set_font(title_run, "Calibri", 18, bold=True)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle.add_run("Proje Gereksinim Özeti")
    set_font(subtitle_run, "Calibri", 13, bold=True)

    intro = document.add_paragraph()
    intro.alignment = WD_ALIGN_PARAGRAPH.CENTER
    intro_run = intro.add_run(
        "Bu doküman, fiş, fatura ve irsaliye belgelerinden OCR ve AI yardımıyla veri çıkaran "
        "ön muhasebe otomasyonu için temel gereksinimleri özetler."
    )
    set_font(intro_run, "Calibri", 11)

    document.add_paragraph("")

    team_heading = document.add_paragraph()
    team_heading_run = team_heading.add_run("Geliştiriciler")
    set_font(team_heading_run, "Calibri", 12, bold=True)

    team_1 = document.add_paragraph()
    team_1_run = team_1.add_run("Kaan Güler - 2204040327")
    set_font(team_1_run, "Calibri", 11)

    team_2 = document.add_paragraph()
    team_2_run = team_2.add_run("HALİL EKREM TONGUÇ - 2104040064")
    set_font(team_2_run, "Calibri", 11)

    add_section(
        document,
        "Fonksiyonel Gereksinimler (Functional Requirements)",
        [
            "Kullanıcı sisteme giriş yapabilmeli, belge yükleyebilmeli ve belge durumunu takip edebilmelidir.",
            "Sistem PDF, PNG, JPG ve JPEG formatındaki fiş, fatura ve irsaliyeleri kabul etmelidir.",
            "OCR ve AI katmanı; belge türü, belge no, tarih, satıcı bilgisi, vergi no ve tutar alanlarını çıkarabilmelidir.",
            "Düşük güvenli sonuçlar manuel inceleme ekranına yönlendirilmelidir.",
            "Onaylanan belgeler için cari ve temel borç/alacak kaydı oluşturulmalıdır.",
        ],
    )

    add_section(
        document,
        "Fonksiyonel Olmayan Gereksinimler (Nonfunctional Requirements)",
        [
            "Sistem tek sayfalık standart bir belgeyi kısa sürede işleyebilmelidir.",
            "Arayüz masaüstü ve mobil cihazlarda temel kullanım için uyumlu olmalıdır.",
            "Şifreler güvenli biçimde saklanmalı, dosya erişimi yetki kontrollü olmalıdır.",
            "OCR ve LLM sağlayıcıları ileride değiştirilebilecek şekilde modüler tasarlanmalıdır.",
        ],
    )

    add_section(
        document,
        "Veri Gereksinimleri (Data Requirements)",
        [
            "Kullanıcı, şirket, cari, belge ve ödeme verileri ayrı yapılarda tutulmalıdır.",
            "Belge üst verisi, dosya bilgisi, OCR çıktısı ve AI normalize sonucu birbirinden ayrılmalıdır.",
            "Mükerrer belge tespiti için belge parmak izi benzeri bir fingerprint alanı tutulmalıdır.",
            "Tüm kritik işlemler denetim kaydı olarak saklanmalıdır.",
        ],
    )

    add_section(
        document,
        "Kullanıcı Gereksinimleri (User Requirements)",
        [
            "Admin kullanıcı ayarları, entegrasyonları ve kullanıcı yönetimini yapabilmelidir.",
            "Operatör kullanıcı belge yükleme, inceleme, düzeltme ve onay işlemlerini yapabilmelidir.",
            "Kullanıcı, sistemin hangi alanı neden şüpheli gördüğünü ekranda anlayabilmelidir.",
        ],
    )

    add_section(
        document,
        "Kullanıcı Arayüzü Gereksinimleri (User Interface Requirements)",
        [
            "Giriş ekranında e-posta, şifre ve giriş butonu bulunmalıdır.",
            "Belge listesi ekranı; filtre, durum etiketi ve temel belge bilgilerini göstermelidir.",
            "Belge detay ekranında solda belge önizleme, ortada OCR metni, sağda düzenlenebilir alanlar yer almalıdır.",
            "Dashboard ekranında bekleyen inceleme, hata ve günlük belge sayıları özetlenmelidir.",
        ],
    )

    design_heading = document.add_paragraph()
    design_heading_run = design_heading.add_run("Tasarım (Design)")
    set_font(design_heading_run, "Calibri", 12, bold=True)

    design_text = document.add_paragraph()
    design_text_run = design_text.add_run("Sistem akışı aşağıdaki mermaid diyagramı ile özetlenmiştir:")
    set_font(design_text_run, "Calibri", 11)

    mermaid = document.add_paragraph()
    mermaid.paragraph_format.space_before = Pt(4)
    mermaid_run = mermaid.add_run(
        "```mermaid\n"
        "flowchart LR\n"
        "    A[Kullanici] --> B[Web Arayuzu]\n"
        "    B --> C[FastAPI API]\n"
        "    C --> D[Belge Yukleme Servisi]\n"
        "    D --> E[OCR Katmani]\n"
        "    E --> F[LLM / Alan Cikarimi]\n"
        "    F --> G[PostgreSQL]\n"
        "    G --> H[Cari ve Belge Takibi]\n"
        "    C --> I[Mail Bildirim Servisi]\n"
        "```\n"
    )
    set_font(mermaid_run, "Consolas", 10)

    closing = document.add_paragraph()
    closing_run = closing.add_run(
        "Bu gereksinim listesi, projenin ilk MVP sürümünü tanımlamak için hazırlanmıştır ve uygulama geliştikçe detaylandırılacaktır."
    )
    set_font(closing_run, "Calibri", 11)

    document.save(OUTPUT_PATH)
    return OUTPUT_PATH


if __name__ == "__main__":
    output = generate_docx()
    print(f"Word document generated at: {output}")


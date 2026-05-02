const BELGE_TURU_ETIKETLERI: Record<string, string> = {
  receipt: "Fiş",
  invoice: "Fatura",
  delivery_note: "İrsaliye",
};

const BELGE_DURUMU_ETIKETLERI: Record<string, string> = {
  uploaded: "Yüklendi",
  processing: "İşleniyor",
  needs_review: "İnceleme bekliyor",
  approved: "Onaylandı",
  rejected: "Reddedildi",
  failed: "Başarısız",
};

const HAREKET_YONU_ETIKETLERI: Record<string, string> = {
  debit: "Borç",
  credit: "Alacak",
  mixed: "Karma",
};

const CARI_TIPI_ETIKETLERI: Record<string, string> = {
  customer: "Müşteri",
  vendor: "Tedarikçi",
  mixed: "Karma",
};

const ODEME_DURUMU_ETIKETLERI: Record<string, string> = {
  unpaid: "Ödenmedi",
  partially_paid: "Kısmen ödendi",
  paid: "Ödendi",
  other: "Diğer",
  unknown: "Bilinmiyor",
};

const INCELEME_NEDENI_ETIKETLERI: Record<string, string> = {
  low_confidence: "Düşük güven",
  missing_core_fields: "Temel alanlar eksik",
  vat_total_mismatch: "KDV toplamı uyuşmuyor",
  duplicate_document: "Mükerrer belge",
};

const POSTA_SAGLAYICISI_ETIKETLERI: Record<string, string> = {
  console: "Konsol",
  smtp: "SMTP",
};

const ROL_ETIKETLERI: Record<string, string> = {
  admin: "Admin",
  operator: "Operatör",
};

const OCR_SAGLAYICISI_ETIKETLERI: Record<string, string> = {
  mock: "Mock",
  openai_vision: "OpenAI Vision",
  paddleocr: "PaddleOCR",
  mistral_ocr_2: "Mistral OCR",
};

const LLM_SAGLAYICISI_ETIKETLERI: Record<string, string> = {
  heuristic: "Kurallı",
  openai: "OpenAI",
  mistral: "Mistral",
};

const ENTEGRASYON_ETIKETLERI: Record<string, string> = {
  none: "Yok",
  logo: "Logo",
  parasut: "Paraşüt",
  mikro: "Mikro",
};

function etiketiBul(harita: Record<string, string>, kod: string): string {
  return harita[kod] ?? kod;
}

export function belgeTuruEtiketi(kod: string): string {
  return etiketiBul(BELGE_TURU_ETIKETLERI, kod);
}

export function belgeDurumuEtiketi(kod: string): string {
  return etiketiBul(BELGE_DURUMU_ETIKETLERI, kod);
}

export function hareketYonuEtiketi(kod: string): string {
  return etiketiBul(HAREKET_YONU_ETIKETLERI, kod);
}

export function cariTipiEtiketi(kod: string): string {
  return etiketiBul(CARI_TIPI_ETIKETLERI, kod);
}

export function odemeDurumuEtiketi(kod: string): string {
  return etiketiBul(ODEME_DURUMU_ETIKETLERI, kod);
}

export function incelemeNedeniEtiketi(kod: string): string {
  return etiketiBul(INCELEME_NEDENI_ETIKETLERI, kod);
}

export function postaSaglayicisiEtiketi(kod: string): string {
  return etiketiBul(POSTA_SAGLAYICISI_ETIKETLERI, kod);
}

export function rolEtiketi(kod: string): string {
  return etiketiBul(ROL_ETIKETLERI, kod);
}

export function ocrSaglayicisiEtiketi(kod: string): string {
  return etiketiBul(OCR_SAGLAYICISI_ETIKETLERI, kod);
}

export function llmSaglayicisiEtiketi(kod: string): string {
  return etiketiBul(LLM_SAGLAYICISI_ETIKETLERI, kod);
}

export function entegrasyonEtiketi(kod: string): string {
  return etiketiBul(ENTEGRASYON_ETIKETLERI, kod);
}

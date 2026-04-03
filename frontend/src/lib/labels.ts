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

export function odemeDurumuEtiketi(kod: string): string {
  return etiketiBul(ODEME_DURUMU_ETIKETLERI, kod);
}

export function incelemeNedeniEtiketi(kod: string): string {
  return etiketiBul(INCELEME_NEDENI_ETIKETLERI, kod);
}

export function postaSaglayicisiEtiketi(kod: string): string {
  return etiketiBul(POSTA_SAGLAYICISI_ETIKETLERI, kod);
}

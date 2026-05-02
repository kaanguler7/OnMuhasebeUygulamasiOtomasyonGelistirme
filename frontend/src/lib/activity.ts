import type { ActivityLog } from "./types";
import {
  belgeDurumuEtiketi,
  belgeTuruEtiketi,
  entegrasyonEtiketi,
  hareketYonuEtiketi,
  incelemeNedeniEtiketi,
  llmSaglayicisiEtiketi,
  ocrSaglayicisiEtiketi,
  odemeDurumuEtiketi,
  postaSaglayicisiEtiketi,
  rolEtiketi,
} from "./labels";

type ActivityRecord = Record<string, unknown>;

type ActivityTone = "status-approved" | "status-failed" | "status-needs_review" | "status-processing" | "subtle";

export type ActivityViewModel = {
  title: string;
  summary: string;
  entityLabel: string;
  toneClass: ActivityTone;
  details: Array<{ label: string; value: string }>;
  technicalDetails: Array<{ title: string; value: string }>;
};

const ENTITY_LABELS: Record<string, string> = {
  document: "Belge",
  counterparty: "Cari",
  payment: "Ödeme",
  settings: "Ayar",
  auth: "Oturum",
  user: "Kullanıcı",
};

const FIELD_LABELS: Record<string, string> = {
  accounting_auto_export: "Otomatik aktarım",
  accounting_base_url: "Bağlantı adresi",
  accounting_company_code: "Şirket kodu",
  accounting_provider: "Entegrasyon",
  accounting_username: "Kullanıcı adı",
  action: "İşlem",
  amount: "Tutar",
  confidence_score: "Güven oranı",
  demo_admin_email: "Bildirim adresi",
  document_number: "Belge no",
  document_type: "Belge türü",
  due_date: "Vade tarihi",
  email: "E-posta",
  error: "Hata",
  existing_document_id: "Mükerrer kayıt",
  external_reference: "Referans",
  filename: "Dosya",
  full_name: "Ad soyad",
  grand_total: "Genel toplam",
  is_active: "Durum",
  issue_date: "Belge tarihi",
  legal_name: "Cari unvanı",
  llm_provider: "Yapay zeka sağlayıcısı",
  mail_provider: "Posta sağlayıcısı",
  mistral_model: "Mistral modeli",
  notes: "Not",
  notification_code: "Bildirim türü",
  ocr_provider: "OCR sağlayıcısı",
  openai_model: "OpenAI modeli",
  payment_date: "Ödeme tarihi",
  payment_method: "Ödeme şekli",
  phone: "Telefon",
  provider_name: "Sağlayıcı",
  recipient_email: "Alıcı e-posta",
  reason_code: "İnceleme nedeni",
  reference_no: "Referans no",
  role_code: "Rol",
  seller_name: "Satıcı",
  seller_tax_id: "Vergi no",
  smtp_host: "SMTP sunucusu",
  smtp_port: "SMTP portu",
  smtp_sender: "Gönderen adresi",
  status: "Durum",
  subtotal: "Ara toplam",
  tax_id: "Vergi no",
  tax_office: "Vergi dairesi",
  vat_total: "KDV",
};

const ACTION_FIELDS: Record<string, string[]> = {
  upload_document: ["filename"],
  scan_document: ["document_id"],
  reprocess_document: ["document_id"],
  process_document: ["document_type", "seller_name", "document_number", "issue_date", "grand_total", "confidence_score"],
  process_failed: ["error", "ocr_provider", "llm_provider"],
  duplicate_document_rejected: ["existing_document_id", "document_number", "issue_date", "grand_total"],
  review_approve: ["document_number", "issue_date", "grand_total", "notes"],
  review_correct_and_approve: ["document_number", "issue_date", "grand_total", "notes"],
  review_reject: ["document_number", "issue_date", "grand_total", "notes"],
  create_counterparty: ["legal_name", "tax_id", "tax_office", "email", "phone"],
  create_payment: ["amount", "payment_date", "payment_method", "reference_no"],
  create_company_user: ["email", "role_code"],
  update_company_user: ["full_name", "role_code", "is_active"],
  update_mail_config: ["mail_provider", "smtp_host", "smtp_port", "smtp_sender"],
  update_system_config: ["ocr_provider", "llm_provider", "openai_model", "mistral_model", "demo_admin_email"],
  update_integration_config: [
    "accounting_provider",
    "accounting_base_url",
    "accounting_company_code",
    "accounting_username",
    "accounting_auto_export",
  ],
  test_email: ["recipient_email", "status"],
  login: ["email"],
  refresh_token: ["email"],
  accounting_export_prepared: ["provider_name", "status", "external_reference"],
  accounting_export_failed: ["provider_name", "error"],
};

function toRecord(payload: unknown): ActivityRecord | null {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    return null;
  }
  return payload as ActivityRecord;
}

function formatDate(value: string): string {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  return parsed.toLocaleDateString("tr-TR");
}

function formatDateTime(value: string): string {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  return parsed.toLocaleString("tr-TR");
}

function formatAmount(value: number | string, currency = "TL"): string {
  const numeric = typeof value === "number" ? value : Number(value);
  if (Number.isNaN(numeric)) {
    return `${value} ${currency}`;
  }
  return `${new Intl.NumberFormat("tr-TR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(numeric)} ${currency}`;
}

function formatBoolean(value: boolean): string {
  return value ? "Aktif" : "Pasif";
}

function formatStatus(value: string): string {
  const map: Record<string, string> = {
    prepared: "Hazırlandı",
    processing: "İşleniyor",
    failed: "Başarısız",
    approved: "Onaylandı",
    rejected: "Reddedildi",
    uploaded: "Yüklendi",
    sent: "Gönderildi",
  };
  return map[value] ?? value;
}

function formatPaymentMethod(value: string): string {
  const map: Record<string, string> = {
    cash: "Nakit",
    card: "Kart",
    bank_transfer: "Banka transferi",
    other: "Diğer",
  };
  return map[value] ?? value;
}

function formatValue(key: string, value: unknown): string {
  if (value == null || value === "") {
    return "-";
  }
  if (typeof value === "boolean") {
    return formatBoolean(value);
  }
  if (typeof value === "number") {
    if (key === "confidence_score") {
      return `%${Math.round(value * 100)}`;
    }
    if (["amount", "subtotal", "vat_total", "grand_total"].includes(key)) {
      return formatAmount(value);
    }
    return String(value);
  }
  if (typeof value !== "string") {
    return JSON.stringify(value, null, 2);
  }

  if (key.endsWith("_date")) {
    return formatDate(value);
  }
  if (key.endsWith("_at")) {
    return formatDateTime(value);
  }
  if (["amount", "subtotal", "vat_total", "grand_total"].includes(key)) {
    return formatAmount(value);
  }
  if (key === "document_type") {
    return belgeTuruEtiketi(value);
  }
  if (key === "status") {
    return formatStatus(value);
  }
  if (key === "document_status") {
    return belgeDurumuEtiketi(value);
  }
  if (key === "direction") {
    return hareketYonuEtiketi(value);
  }
  if (key === "payment_status") {
    return odemeDurumuEtiketi(value);
  }
  if (key === "reason_code") {
    return incelemeNedeniEtiketi(value);
  }
  if (key === "role_code") {
    return rolEtiketi(value);
  }
  if (key === "ocr_provider") {
    return ocrSaglayicisiEtiketi(value);
  }
  if (key === "llm_provider") {
    return llmSaglayicisiEtiketi(value);
  }
  if (key === "mail_provider") {
    return postaSaglayicisiEtiketi(value);
  }
  if (key === "accounting_provider" || key === "provider_name") {
    return entegrasyonEtiketi(value);
  }
  if (key === "payment_method") {
    return formatPaymentMethod(value);
  }
  if (key === "confidence_score") {
    return `%${Math.round(Number(value) * 100)}`;
  }
  return value;
}

function normalizeForCompare(value: unknown): string {
  if (value == null) {
    return "";
  }
  if (typeof value === "object") {
    return JSON.stringify(value);
  }
  return String(value);
}

function getToneClass(actionCode: string): ActivityTone {
  if (["process_failed", "accounting_export_failed", "review_reject"].includes(actionCode)) {
    return "status-failed";
  }
  if (["duplicate_document_rejected"].includes(actionCode)) {
    return "status-needs_review";
  }
  if (["upload_document", "scan_document", "reprocess_document"].includes(actionCode)) {
    return "status-processing";
  }
  if (["process_document", "review_approve", "review_correct_and_approve", "create_payment", "accounting_export_prepared"].includes(actionCode)) {
    return "status-approved";
  }
  return "subtle";
}

function getEntityLabel(log: ActivityLog): string {
  const entityName = ENTITY_LABELS[log.entity_name] ?? log.entity_name;
  return `${entityName} #${log.entity_id}`;
}

function getActionTitle(actionCode: string): string {
  const titles: Record<string, string> = {
    accounting_export_failed: "Muhasebe aktarımı başarısız",
    accounting_export_prepared: "Muhasebe aktarımı hazırlandı",
    create_company_user: "Kullanıcı eklendi",
    create_counterparty: "Cari oluşturuldu",
    create_payment: "Ödeme kaydedildi",
    duplicate_document_rejected: "Mükerrer belge bulundu",
    login: "Oturum açıldı",
    process_document: "Belge işlendi",
    process_failed: "Belge işlenemedi",
    refresh_token: "Oturum yenilendi",
    reprocess_document: "Belge yeniden işlendi",
    review_approve: "Belge onaylandı",
    review_correct_and_approve: "Belge düzeltilip onaylandı",
    review_reject: "Belge reddedildi",
    scan_document: "Belge işleme başlatıldı",
    test_email: "Deneme e-postası gönderildi",
    update_company_user: "Kullanıcı güncellendi",
    update_integration_config: "Entegrasyon ayarları güncellendi",
    update_mail_config: "E-posta ayarları güncellendi",
    update_system_config: "Sistem ayarları güncellendi",
    upload_document: "Belge yüklendi",
  };
  return titles[actionCode] ?? "İşlem kaydı";
}

function buildSummary(log: ActivityLog, before: ActivityRecord | null, after: ActivityRecord | null): string {
  switch (log.action_code) {
    case "upload_document":
      return `${formatValue("filename", after?.filename)} sisteme yüklendi.`;
    case "scan_document":
    case "reprocess_document":
      return `${getEntityLabel(log)} yeniden işlem sırasına alındı.`;
    case "process_document": {
      const parts = [
        after?.seller_name ? String(after.seller_name) : null,
        after?.document_number ? `Belge no: ${after.document_number}` : null,
        after?.grand_total ? `Toplam: ${formatValue("grand_total", after.grand_total)}` : null,
      ].filter(Boolean);
      return parts.length ? parts.join(" · ") : `${getEntityLabel(log)} başarıyla işlendi.`;
    }
    case "process_failed":
      return typeof after?.error === "string" ? after.error : `${getEntityLabel(log)} işlenemedi.`;
    case "duplicate_document_rejected":
      return after?.existing_document_id
        ? `${getEntityLabel(log)} daha önce yüklenen belge #${after.existing_document_id} ile eşleşti.`
        : `${getEntityLabel(log)} mükerrer olarak işaretlendi.`;
    case "review_approve":
      return `${getEntityLabel(log)} muhasebe onayından geçti.`;
    case "review_correct_and_approve":
      return `${getEntityLabel(log)} gerekli düzeltmeler sonrası onaylandı.`;
    case "review_reject":
      return `${getEntityLabel(log)} reddedildi ve işleme alınmadı.`;
    case "create_counterparty":
      return after?.legal_name ? `${after.legal_name} için yeni cari kartı açıldı.` : "Yeni cari kartı açıldı.";
    case "create_payment":
      return after?.amount
        ? `${formatValue("amount", after.amount)} tutarında ödeme kaydedildi.`
        : "Yeni ödeme kaydı oluşturuldu.";
    case "create_company_user":
      return after?.email ? `${after.email} şirkete kullanıcı olarak eklendi.` : "Yeni kullanıcı eklendi.";
    case "update_company_user":
      return after?.full_name ? `${after.full_name} kullanıcısının bilgileri güncellendi.` : "Kullanıcı bilgileri güncellendi.";
    case "update_mail_config":
      return "SMTP ve e-posta gönderim ayarları güncellendi.";
    case "update_system_config":
      return "OCR, yapay zeka ve bildirim ayarları güncellendi.";
    case "update_integration_config":
      return "Muhasebe entegrasyonu bağlantı ayarları güncellendi.";
    case "test_email":
      return after?.recipient_email
        ? `${after.recipient_email} adresine deneme e-postası gönderildi.`
        : "Deneme e-postası gönderildi.";
    case "login":
      return after?.email ? `${after.email} ile sisteme giriş yapıldı.` : "Sisteme giriş yapıldı.";
    case "refresh_token":
      return "Oturum süresi yenilendi.";
    case "accounting_export_prepared":
      return after?.provider_name
        ? `${formatValue("provider_name", after.provider_name)} için aktarım kaydı hazırlandı.`
        : "Muhasebe aktarımı için kayıt hazırlandı.";
    case "accounting_export_failed":
      return typeof after?.error === "string"
        ? `${formatValue("provider_name", after?.provider_name)} aktarımı başarısız oldu: ${after.error}`
        : "Muhasebe aktarımı başarısız oldu.";
    default:
      return `${getEntityLabel(log)} üzerinde işlem yapıldı.`;
  }
}

function buildDetailRows(log: ActivityLog, before: ActivityRecord | null, after: ActivityRecord | null) {
  const preferredKeys = ACTION_FIELDS[log.action_code] ?? [];
  const rows = preferredKeys
    .map((key) => {
      const beforeValue = before?.[key];
      const afterValue = after?.[key];
      if (beforeValue == null && afterValue == null) {
        return null;
      }
      const label = FIELD_LABELS[key] ?? key;
      if (beforeValue != null && afterValue != null && normalizeForCompare(beforeValue) !== normalizeForCompare(afterValue)) {
        return {
          label,
          value: `${formatValue(key, beforeValue)} -> ${formatValue(key, afterValue)}`,
        };
      }
      return {
        label,
        value: formatValue(key, afterValue ?? beforeValue),
      };
    })
    .filter((item): item is { label: string; value: string } => item !== null)
    .slice(0, 6);

  if (rows.length > 0) {
    return rows;
  }

  const fallbackRecord = after ?? before;
  if (!fallbackRecord) {
    return [];
  }

  return Object.entries(fallbackRecord)
    .filter(([key, value]) => FIELD_LABELS[key] && value != null && key !== "email")
    .slice(0, 4)
    .map(([key, value]) => ({
      label: FIELD_LABELS[key] ?? key,
      value: formatValue(key, value),
    }));
}

function serializeTechnicalPayload(payload: unknown): string | null {
  if (payload == null) {
    return null;
  }
  if (typeof payload === "string") {
    return payload;
  }
  return JSON.stringify(payload, null, 2);
}

export function hazirlaAktivite(log: ActivityLog): ActivityViewModel {
  const before = toRecord(log.before);
  const after = toRecord(log.after);

  return {
    title: getActionTitle(log.action_code),
    summary: buildSummary(log, before, after),
    entityLabel: getEntityLabel(log),
    toneClass: getToneClass(log.action_code),
    details: buildDetailRows(log, before, after),
    technicalDetails: [
      { title: "Öncesi", value: serializeTechnicalPayload(log.before) ?? "-" },
      { title: "Sonrası", value: serializeTechnicalPayload(log.after) ?? "-" },
    ],
  };
}

import type {
  Counterparty,
  CounterpartyDetail,
  DashboardSummary,
  DocumentDetail,
  DocumentListItem,
} from "./types";

export const mockDashboard: DashboardSummary = {
  pending_review_count: 4,
  failed_count: 1,
  uploaded_today_count: 8,
  latest_documents: [
    { id: 1, document_number: "FTR-2026-001", grand_total: 1200 },
    { id: 2, document_number: "FIS-2026-091", grand_total: 850 },
  ],
};

export const mockDocuments: DocumentListItem[] = [
  {
    id: 1,
    document_type: "invoice",
    document_status: "needs_review",
    issue_date: "2026-03-02",
    document_number: "FTR-2026-001",
    counterparty_name: "ABC Tedarik Ltd",
    grand_total: 1200,
    currency: "TL",
    confidence_score: 0.76,
    created_at: "2026-03-02T10:00:00Z",
  },
  {
    id: 2,
    document_type: "receipt",
    document_status: "approved",
    issue_date: "2026-03-01",
    document_number: "FIS-2026-091",
    counterparty_name: "Market A.S.",
    grand_total: 850,
    currency: "TL",
    confidence_score: 0.92,
    created_at: "2026-03-02T09:00:00Z",
  },
];

export const mockDocumentDetail: DocumentDetail = {
  id: 1,
  document_type: "invoice",
  document_status: "needs_review",
  issue_date: "2026-03-02",
  document_number: "FTR-2026-001",
  currency: "TL",
  subtotal: 1000,
  vat_total: 200,
  grand_total: 1200,
  payment_due_date: null,
  confidence_score: 0.76,
  fingerprint: "1234567890|2026-03-02|1200|FTR-2026-001",
  counterparty_id: 1,
  counterparty_name: "ABC Tedarik Ltd",
  files: [{ id: 1, original_filename: "invoice_001.pdf", storage_path: "storage/uploads/demo.pdf" }],
  ocr_text: "BELGE NO: FTR-2026-001\nTARIH: 02.03.2026\nSATICI: ABC TEDARIK LTD\nGENEL TOPLAM: 1200,00",
  extraction: {
    document_type: "invoice",
    issue_date: "2026-03-02",
    document_number: "FTR-2026-001",
    seller_name: "ABC Tedarik Ltd",
    seller_tax_id: "1234567890",
    currency: "TL",
    subtotal: 1000,
    vat_total: 200,
    grand_total: 1200,
    payment_method: "KART",
    due_date: null,
    notes: "Dusuk guven nedeniyle kontrol gerekli",
    line_items: [{ description: "Ornek satir", line_total: 1200 }],
    confidence_score: 0.76,
    warnings: ["KDV tutari dogrulandi, cari eslesmesi manuel kontrol edilmeli."],
  },
  review_tasks: [
    { id: 1, status: "open", reason_code: "low_confidence", created_at: "2026-03-02T10:10:00Z" },
  ],
  latest_error: null,
  audit_logs: [
    {
      id: 1,
      user_id: 1,
      user_email: "admin@example.com",
      user_name: "Demo Admin",
      entity_name: "document",
      entity_id: 1,
      action_code: "upload_document",
      before: null,
      after: { filename: "invoice_001.pdf" },
      created_at: "2026-03-02T10:00:00Z",
    },
  ],
  notifications: [],
  warnings: ["KDV tutari dogrulandi, cari eslesmesi manuel kontrol edilmeli."],
};

export const mockCounterparties: Counterparty[] = [
  {
    id: 1,
    legal_name: "ABC Tedarik Ltd",
    tax_id: "1234567890",
    tax_office: "Kadikoy",
    email: null,
    phone: null,
  },
  {
    id: 2,
    legal_name: "Market A.S.",
    tax_id: "9876543210",
    tax_office: "Besiktas",
    email: null,
    phone: null,
  },
];

export const mockCounterpartyDetail: CounterpartyDetail = {
  ...mockCounterparties[0],
  open_balance: 12450,
  recent_documents: [
    { id: 1, document_number: "FTR-2026-001", grand_total: 1200 },
    { id: 3, document_number: "IRS-2026-015", grand_total: null },
  ],
  movements: [
    { id: 1, direction: "debit", amount: 3450, due_date: "2026-03-15", payment_status: "unpaid" },
    { id: 2, direction: "debit", amount: 850, due_date: "2026-03-20", payment_status: "unpaid" },
  ],
};

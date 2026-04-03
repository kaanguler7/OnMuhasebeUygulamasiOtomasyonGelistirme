export type DocumentListItem = {
  id: number;
  document_type: string;
  document_status: string;
  issue_date: string | null;
  document_number: string | null;
  counterparty_name: string | null;
  grand_total: number | null;
  currency: string;
  confidence_score: number | null;
  created_at: string;
};

export type DashboardSummary = {
  pending_review_count: number;
  failed_count: number;
  uploaded_today_count: number;
  latest_documents: Array<{
    id: number;
    document_number: string | null;
    grand_total: number | null;
  }>;
};

export type Counterparty = {
  id: number;
  legal_name: string;
  tax_id: string | null;
  tax_office: string | null;
  email: string | null;
  phone: string | null;
};

export type CounterpartyDetail = Counterparty & {
  open_balance: number;
  recent_documents: Array<{ id: number; document_number: string | null; grand_total: number | null }>;
  movements: Array<{
    id: number;
    direction: string;
    amount: number;
    due_date: string | null;
    payment_status: string;
  }>;
};

export type DocumentDetail = {
  id: number;
  document_type: string;
  document_status: string;
  issue_date: string | null;
  document_number: string | null;
  currency: string;
  subtotal: number | null;
  vat_total: number | null;
  grand_total: number | null;
  payment_due_date: string | null;
  confidence_score: number | null;
  fingerprint: string | null;
  counterparty_id: number | null;
  counterparty_name: string | null;
  files: Array<{ id: number; original_filename: string; storage_path: string }>;
  ocr_text: string | null;
  extraction: {
    document_type: string;
    issue_date: string | null;
    document_number: string | null;
    seller_name: string | null;
    seller_tax_id: string | null;
    currency: string;
    subtotal: number | null;
    vat_total: number | null;
    grand_total: number | null;
    payment_method: string | null;
    due_date: string | null;
    notes: string | null;
    line_items: Array<{ description: string; line_total: number | null }>;
    confidence_score: number;
    warnings: string[];
  } | null;
  review_tasks: Array<{ id: number; status: string; reason_code: string; created_at: string }>;
  latest_error: string | null;
  audit_logs: ActivityLog[];
  notifications: NotificationEvent[];
  warnings: string[];
};

export type ActivityLog = {
  id: number;
  user_id: number | null;
  user_email: string | null;
  user_name: string | null;
  entity_name: string;
  entity_id: number;
  action_code: string;
  before: unknown;
  after: unknown;
  created_at: string;
};

export type NotificationEvent = {
  id: number;
  notification_type: string;
  recipient_email: string;
  status: string;
  sent_at: string | null;
  error_message: string | null;
};

export type MailSettings = {
  mail_provider: "console" | "smtp";
  smtp_host: string;
  smtp_port: number;
  smtp_username: string | null;
  smtp_sender: string;
  smtp_use_tls: boolean;
  smtp_use_ssl: boolean;
  smtp_password_set: boolean;
  default_test_recipient: string;
};

export type MailSettingsPayload = {
  mail_provider: "console" | "smtp";
  smtp_host: string;
  smtp_port: number;
  smtp_username: string | null;
  smtp_password?: string | null;
  clear_smtp_password: boolean;
  smtp_sender: string;
  smtp_use_tls: boolean;
  smtp_use_ssl: boolean;
};

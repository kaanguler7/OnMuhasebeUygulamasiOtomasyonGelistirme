export type DecimalValue = number | string;

export type CurrentUser = {
  id: number;
  full_name: string;
  email: string;
  company_id: number;
  role_code: "admin" | "operator";
  role_name: string;
};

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
  account_codes: string[];
  created_at: string;
};

export type DocumentListFilters = {
  search?: string;
  document_status?: string;
  document_type?: string;
  account_code?: string;
  limit?: number;
};

export type DashboardSummary = {
  period_label: string;
  pending_review_count: number;
  failed_count: number;
  uploaded_today_count: number;
  approved_count: number;
  total_documents: number;
  total_income: number;
  total_expense: number;
  total_vat: number;
  net_cashflow: number;
  average_confidence_score: number;
  latest_documents: Array<{
    id: number;
    document_number: string | null;
    grand_total: number | null;
    document_status: string;
    document_type: string;
    issue_date: string | null;
    counterparty_name: string | null;
    currency: string;
    created_at: string;
  }>;
  status_breakdown: Array<{
    code: string;
    label: string;
    count: number;
  }>;
  daily_totals: Array<{
    date: string;
    label: string;
    income_total: number;
    expense_total: number;
    document_count: number;
  }>;
  top_counterparties: Array<{
    id: number;
    legal_name: string;
    total_amount: number;
    document_count: number;
  }>;
};

export type Counterparty = {
  id: number;
  legal_name: string;
  tax_id: string | null;
  tax_office: string | null;
  email: string | null;
  phone: string | null;
  counterparty_type: string;
  counterparty_type_label: string;
  accounts: Array<{
    code: string;
    name: string;
    parent_code: string;
  }>;
  open_balance: number;
  open_balance_direction: string | null;
  document_count: number;
  unpaid_document_count: number;
  last_document_date: string | null;
};

export type CounterpartyFilters = {
  search?: string;
  counterparty_type?: string;
  account_code?: string;
  limit?: number;
};

export type CounterpartyDetail = Counterparty & {
  recent_documents: Array<{
    id: number;
    document_number: string | null;
    issue_date: string | null;
    document_type: string;
    document_status: string;
    grand_total: number | null;
    currency: string;
    account_codes: string[];
  }>;
  movements: Array<{
    id: number;
    direction: string;
    amount: number;
    currency: string;
    due_date: string | null;
    payment_status: string;
    source_document_id: number | null;
    document_number: string | null;
    document_date: string | null;
  }>;
};

export type ConfidenceComponent = {
  code: string;
  label: string;
  score: number;
  weight: number;
  weighted_score: number;
  status: "good" | "warning" | "critical" | string;
  summary: string;
};

export type ConfidenceBreakdown = {
  final_score: number;
  review_threshold: number;
  recommendation: "approve" | "needs_review" | string;
  summary: string | null;
  components: ConfidenceComponent[];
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
  files: Array<{
    id: number;
    original_filename: string;
    storage_path: string;
    mime_type: string;
    file_size: number;
  }>;
  ocr_text: string | null;
  extraction: {
    document_type: string;
    business_flow: "income" | "expense" | string;
    issue_date: string | null;
    document_number: string | null;
    seller_name: string | null;
    seller_tax_id: string | null;
    counterparty_name: string | null;
    counterparty_tax_id: string | null;
    currency: string;
    subtotal: number | null;
    vat_total: number | null;
    grand_total: number | null;
    payment_method: string | null;
    due_date: string | null;
    notes: string | null;
    line_items: Array<{ description: string; line_total: number | null }>;
    confidence_score: number;
    confidence_breakdown?: ConfidenceBreakdown | null;
    warnings: string[];
  } | null;
  review_tasks: Array<{ id: number; status: string; reason_code: string; created_at: string }>;
  latest_error: string | null;
  audit_logs: ActivityLog[];
  notifications: NotificationEvent[];
  warnings: string[];
  exports: Array<{
    id: number;
    provider_name: string;
    status: string;
    external_reference: string | null;
    error_message: string | null;
    exported_at: string | null;
    created_at: string;
    request_payload: Record<string, unknown> | null;
    response_payload: Record<string, unknown> | null;
  }>;
  accounting_entry: {
    id: number;
    status: string;
    entry_date: string | null;
    description: string | null;
    total_debit: number;
    total_credit: number;
    is_balanced: boolean;
    lines: Array<{
      id: number;
      line_no: number;
      account_code: string;
      account_name: string;
      description: string;
      debit: number;
      credit: number;
    }>;
  } | null;
};

export type ChartAccount = {
  code: string;
  name: string;
  account_class: string;
  account_group: string;
  normal_balance: string;
  is_postable: boolean;
  is_active: boolean;
};

export type AccountPlanSummary = {
  start_date: string;
  end_date: string;
  date_basis: string;
  date_basis_label: string;
  period_label: string;
  total_income: DecimalValue;
  total_expense: DecimalValue;
  net_result: DecimalValue;
  total_debit: DecimalValue;
  total_credit: DecimalValue;
  account_count: number;
  active_account_count: number;
  items: Array<{
    code: string;
    name: string;
    meaning: string;
    account_class: string;
    account_group: string;
    normal_balance: string;
    total_debit: DecimalValue;
    total_credit: DecimalValue;
    income_total: DecimalValue;
    expense_total: DecimalValue;
    net_balance: DecimalValue;
    document_count: number;
    documents: Array<{
      id: number;
      document_number: string | null;
      issue_date: string | null;
      created_at: string;
      counterparty_name: string | null;
      grand_total: DecimalValue | null;
      line_debit: DecimalValue;
      line_credit: DecimalValue;
    }>;
  }>;
};

export type AccountPlanSummaryFilters = {
  start_date?: string;
  end_date?: string;
  date_basis?: string;
};

export type DocumentJobStatus = {
  document_id: number;
  document_status: string;
  ocr_status: string | null;
  extraction_status: string | null;
  review_status: string | null;
  last_error: string | null;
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

export type SystemSettings = {
  ocr_provider: "mock" | "openai_vision" | "paddleocr" | "mistral_ocr_2";
  llm_provider: "heuristic" | "openai" | "mistral";
  openai_model: string;
  mistral_model: string;
  openai_api_key_set: boolean;
  mistral_api_key_set: boolean;
  demo_admin_email: string;
};

export type SystemSettingsPayload = {
  ocr_provider: "mock" | "openai_vision" | "paddleocr" | "mistral_ocr_2";
  llm_provider: "heuristic" | "openai" | "mistral";
  openai_model: string;
  mistral_model: string;
  openai_api_key?: string | null;
  clear_openai_api_key: boolean;
  mistral_api_key?: string | null;
  clear_mistral_api_key: boolean;
  demo_admin_email: string;
};

export type IntegrationSettings = {
  accounting_provider: "none" | "logo" | "parasut" | "mikro";
  accounting_base_url: string;
  accounting_username: string | null;
  accounting_company_code: string | null;
  accounting_auto_export: boolean;
  accounting_api_key_set: boolean;
  accounting_password_set: boolean;
};

export type IntegrationSettingsPayload = {
  accounting_provider: "none" | "logo" | "parasut" | "mikro";
  accounting_base_url: string;
  accounting_username: string | null;
  accounting_company_code: string | null;
  accounting_auto_export: boolean;
  accounting_api_key?: string | null;
  clear_accounting_api_key: boolean;
  accounting_password?: string | null;
  clear_accounting_password: boolean;
};

export type CompanyUserRecord = {
  user_id: number;
  full_name: string;
  email: string;
  role_code: "admin" | "operator";
  role_name: string;
  is_active: boolean;
  created_at: string;
};

export type CompanyUserCreatePayload = {
  full_name: string;
  email: string;
  password: string;
  role_code: "admin" | "operator";
};

export type CompanyUserUpdatePayload = {
  full_name?: string;
  password?: string;
  role_code?: "admin" | "operator";
  is_active?: boolean;
};

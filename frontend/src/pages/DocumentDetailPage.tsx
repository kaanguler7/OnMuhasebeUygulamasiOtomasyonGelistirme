import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { useNavigate, useParams } from "react-router-dom";
import { ActivityFeed } from "../components/ActivityFeed";
import { ConfidenceBreakdownPanel } from "../components/ConfidenceBreakdownPanel";
import {
  downloadDocumentFile,
  exportDocumentToAccounting,
  getDocument,
  getDocumentPreviewBlob,
  getJobStatus,
  reprocessDocument,
  reviewDocument,
} from "../lib/api";
import { formatCurrency } from "../lib/format";

type ReviewForm = {
  business_flow: "income" | "expense";
  issue_date: string;
  document_number: string;
  subtotal: number;
  vat_total: number;
  grand_total: number;
  notes: string;
};

type ReviewActionCode = "approve" | "reject" | "correct_and_approve";

function cleanText(value: string): string | undefined {
  const trimmed = value.trim();
  return trimmed ? trimmed : undefined;
}

function cleanNumber(value: number): number | undefined {
  return Number.isFinite(value) ? value : undefined;
}

function jobStatusLabel(value: string | null): string {
  const labels: Record<string, string> = {
    completed: "tamamlandı",
    failed: "hata aldı",
    pending: "bekliyor",
    running: "çalışıyor",
    open: "açık",
    resolved: "kapandı",
  };
  return value ? labels[value] ?? value : "-";
}

export function DocumentDetailPage() {
  const { id = "1" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { data, refetch, isLoading, error } = useQuery({
    queryKey: ["document", id],
    queryFn: () => getDocument(id),
  });
  const { register, handleSubmit, reset } = useForm<ReviewForm>();
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewMimeType, setPreviewMimeType] = useState<string | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);
  const [isReprocessing, setIsReprocessing] = useState(false);
  const [reprocessStatus, setReprocessStatus] = useState<string | null>(null);
  const [reprocessError, setReprocessError] = useState<string | null>(null);
  const [isExporting, setIsExporting] = useState(false);
  const [exportStatus, setExportStatus] = useState<string | null>(null);
  const [reviewAction, setReviewAction] = useState<ReviewActionCode | null>(null);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [reviewStatus, setReviewStatus] = useState<string | null>(null);

  useEffect(() => {
    if (!data) {
      return;
    }
    reset({
      business_flow: data.extraction?.business_flow === "income" ? "income" : "expense",
      issue_date: data.issue_date ?? "",
      document_number: data.document_number ?? "",
      subtotal: data.subtotal ?? 0,
      vat_total: data.vat_total ?? 0,
      grand_total: data.grand_total ?? 0,
      notes: "",
    });
  }, [data, reset]);

  useEffect(() => {
    let objectUrl: string | null = null;
    let isCancelled = false;

    async function loadPreview() {
      if (!data?.files[0]) {
        setPreviewUrl(null);
        setPreviewError(null);
        return;
      }

      setIsPreviewLoading(true);
      setPreviewError(null);
      try {
        const blob = await getDocumentPreviewBlob(data.id);
        if (isCancelled) {
          return;
        }
        objectUrl = URL.createObjectURL(blob);
        setPreviewUrl(objectUrl);
        setPreviewMimeType(blob.type || null);
      } catch (caught) {
        if (isCancelled) {
          return;
        }
        setPreviewUrl(null);
        setPreviewMimeType(null);
        setPreviewError(caught instanceof Error ? caught.message : "Belge önizlemesi yüklenemedi.");
      } finally {
        if (!isCancelled) {
          setIsPreviewLoading(false);
        }
      }
    }

    void loadPreview();

    return () => {
      isCancelled = true;
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [data]);

  if (isLoading) {
    return <p>Yükleniyor...</p>;
  }

  if (error || !data) {
    return <p className="error-text">{error instanceof Error ? error.message : "Belge alınamadı."}</p>;
  }

  const primaryFile = data.files[0];
  const isPdf =
    previewMimeType === "application/pdf" ||
    (!previewMimeType && primaryFile?.mime_type === "application/pdf");
  const isImage =
    (previewMimeType?.startsWith("image/") ?? false) ||
    (!previewMimeType && Boolean(primaryFile?.mime_type.startsWith("image/")));
  const businessFlow = data.extraction?.business_flow === "income" ? "income" : "expense";
  const businessFlowLabel = businessFlow === "income" ? "Gelir" : "Gider";
  const businessFlowDescription =
    businessFlow === "income"
      ? "Bu belge satış veya tahsilat yönünde yorumlandı."
      : "Bu belge alış veya masraf yönünde yorumlandı.";

  const handleReprocess = async () => {
    setIsReprocessing(true);
    setReprocessStatus("Belge yeniden işleniyor. OCR ve çıkarım sonucu güncellenecek...");
    setReprocessError(null);
    try {
      const result = await reprocessDocument(data.id);
      const [jobStatus] = await Promise.all([
        getJobStatus(data.id),
        refetch(),
        queryClient.invalidateQueries({ queryKey: ["documents"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard"] }),
        queryClient.invalidateQueries({ queryKey: ["counterparties"] }),
        queryClient.invalidateQueries({ queryKey: ["account-plan-summary"] }),
        data.counterparty_id
          ? queryClient.invalidateQueries({ queryKey: ["counterparty", String(data.counterparty_id)] })
          : Promise.resolve(),
      ]);
      if (jobStatus.last_error) {
        setReprocessError(jobStatus.last_error);
        setReprocessStatus(null);
        return;
      }
      setReprocessStatus(
        `${result.message}. Son durum: OCR ${jobStatusLabel(jobStatus.ocr_status)}, çıkarım ${jobStatusLabel(
          jobStatus.extraction_status,
        )}, inceleme ${jobStatusLabel(jobStatus.review_status)}.`,
      );
    } catch (caught) {
      setReprocessError(caught instanceof Error ? caught.message : "Belge yeniden işlenemedi.");
      setReprocessStatus(null);
    } finally {
      setIsReprocessing(false);
    }
  };

  const submit = (action: ReviewActionCode) =>
    handleSubmit(async (values) => {
      setReviewAction(action);
      setReviewError(null);
      setReviewStatus(null);
      try {
        await reviewDocument(data.id, {
          action,
          business_flow: values.business_flow,
          issue_date: cleanText(values.issue_date),
          document_number: cleanText(values.document_number),
          subtotal: cleanNumber(values.subtotal),
          vat_total: cleanNumber(values.vat_total),
          grand_total: cleanNumber(values.grand_total),
          notes: cleanText(values.notes),
        });
        await Promise.all([
          refetch(),
          queryClient.invalidateQueries({ queryKey: ["documents"] }),
          queryClient.invalidateQueries({ queryKey: ["dashboard"] }),
          queryClient.invalidateQueries({ queryKey: ["counterparties"] }),
          queryClient.invalidateQueries({ queryKey: ["account-plan-summary"] }),
          data.counterparty_id
            ? queryClient.invalidateQueries({ queryKey: ["counterparty", String(data.counterparty_id)] })
            : Promise.resolve(),
        ]);
        setReviewStatus("İnceleme kaydedildi.");
        navigate(data.counterparty_id ? `/counterparties/${data.counterparty_id}` : "/documents");
      } catch (caught) {
        setReviewError(caught instanceof Error ? caught.message : "İnceleme kaydedilemedi.");
      } finally {
        setReviewAction(null);
      }
    })();

  return (
    <div className="page-grid">
      <section className="review-grid">
        <section className="panel doc-preview">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Belge</p>
              <h3>Belge önizleme</h3>
            </div>
            <div className="button-row">
              {primaryFile ? (
                <button
                  type="button"
                  className="ghost-button"
                  onClick={async () => {
                    await downloadDocumentFile(data.id, primaryFile.id, primaryFile.original_filename);
                  }}
                >
                  İndir
                </button>
              ) : null}
              <button
                type="button"
                className="ghost-button"
                disabled={isReprocessing}
                onClick={handleReprocess}
              >
                {isReprocessing ? "İşleniyor..." : "Yeniden işle"}
              </button>
            </div>
          </div>
          {reprocessStatus ? <p className="success-text">{reprocessStatus}</p> : null}
          {reprocessError ? <p className="error-text">{reprocessError}</p> : null}
          <div className="preview-box preview-shell">
            {isPreviewLoading ? <p>Önizleme yükleniyor...</p> : null}
            {!isPreviewLoading && previewError ? <p className="error-text">{previewError}</p> : null}
            {!isPreviewLoading && !previewError && previewUrl && isPdf ? (
              <iframe title="Belge önizleme" src={previewUrl} className="preview-frame" />
            ) : null}
            {!isPreviewLoading && !previewError && previewUrl && isImage ? (
              <img src={previewUrl} alt={primaryFile?.original_filename ?? "Belge"} className="preview-image" />
            ) : null}
            {!isPreviewLoading && !previewError && !previewUrl ? (
              <div>
                <p>{primaryFile?.original_filename ?? "Dosya yok"}</p>
                <small className="muted">{primaryFile?.storage_path ?? "-"}</small>
              </div>
            ) : null}
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">
            <h3>OCR metni</h3>
          </div>
          <pre className="ocr-box">{data.ocr_text ?? "OCR sonucu bulunamadı."}</pre>
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Elle inceleme</p>
              <h3>Çıkarılan alanlar</h3>
            </div>
          </div>
          <form className="stack" onSubmit={(event) => event.preventDefault()}>
            <ConfidenceBreakdownPanel
              score={data.confidence_score}
              breakdown={data.extraction?.confidence_breakdown}
            />
            <div className="flow-summary-card">
              <div>
                <p className="eyebrow">Otomatik sınıflandırma</p>
                <strong>{businessFlowLabel}</strong>
                <p className="muted">{businessFlowDescription}</p>
              </div>
              <span className={`status-pill ${businessFlow === "income" ? "status-approved" : "subtle"}`}>
                {businessFlowLabel}
              </span>
            </div>
            <div className="detail-party-grid">
              <div className="stat-tile detail-party-card">
                <p className="eyebrow">Belgeyi düzenleyen</p>
                <strong>{data.extraction?.seller_name ?? "-"}</strong>
                <span className="muted">{data.extraction?.seller_tax_id ?? "Vergi no yok"}</span>
              </div>
              <div className="stat-tile detail-party-card">
                <p className="eyebrow">Muhasebe cari kartı</p>
                <strong>{data.extraction?.counterparty_name ?? data.counterparty_name ?? "-"}</strong>
                <span className="muted">{data.extraction?.counterparty_tax_id ?? "Vergi no yok"}</span>
              </div>
            </div>
            <label>
              <span>Belge yönü</span>
              <select {...register("business_flow")}>
                <option value="expense">Gider</option>
                <option value="income">Gelir</option>
              </select>
            </label>
            <label>
              <span>Tarih</span>
              <input type="date" {...register("issue_date")} />
            </label>
            <label>
              <span>Belge no</span>
              <input {...register("document_number")} />
            </label>
            <label>
              <span>Ara toplam</span>
              <input type="number" step="0.01" {...register("subtotal", { valueAsNumber: true })} />
            </label>
            <label>
              <span>KDV</span>
              <input type="number" step="0.01" {...register("vat_total", { valueAsNumber: true })} />
            </label>
            <label>
              <span>Genel toplam</span>
              <input type="number" step="0.01" {...register("grand_total", { valueAsNumber: true })} />
            </label>
            <label>
              <span>Not</span>
              <textarea rows={4} {...register("notes")} />
            </label>

            {data.latest_error ? <div className="error-text">{data.latest_error}</div> : null}
            {data.warnings.length ? (
              <div className="warning-box">
                {data.warnings.map((warning) => (
                  <p key={warning}>{warning}</p>
                ))}
              </div>
            ) : null}

            <div className="button-row">
              <button
                type="button"
                className="primary-button"
                disabled={Boolean(reviewAction)}
                onClick={() => submit("correct_and_approve")}
              >
                {reviewAction === "correct_and_approve" ? "Kaydediliyor..." : "Düzelt ve onayla"}
              </button>
              <button
                type="button"
                className="ghost-button"
                disabled={Boolean(reviewAction)}
                onClick={() => submit("approve")}
              >
                {reviewAction === "approve" ? "Onaylanıyor..." : "Onayla"}
              </button>
              <button
                type="button"
                className="danger-button"
                disabled={Boolean(reviewAction)}
                onClick={() => submit("reject")}
              >
                {reviewAction === "reject" ? "Reddediliyor..." : "Reddet"}
              </button>
            </div>

            {reviewError ? <p className="error-text">{reviewError}</p> : null}
            {reviewStatus ? <p className="success-text">{reviewStatus}</p> : null}
            {exportStatus ? <p className="success-text">{exportStatus}</p> : null}
          </form>
        </section>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Tek düzen hesap planı</p>
            <h3>Muhasebe fişi taslağı</h3>
          </div>
          {data.accounting_entry ? (
            <span className={`status-pill ${data.accounting_entry.is_balanced ? "status-approved" : "status-failed"}`}>
              {data.accounting_entry.is_balanced ? "Dengeli" : "Dengesiz"}
            </span>
          ) : null}
        </div>
        {data.accounting_entry ? (
          <div className="journal-draft">
            <div className="stat-strip journal-summary">
              <div className="stat-tile">
                <p className="eyebrow">Durum</p>
                <strong>{data.accounting_entry.status}</strong>
              </div>
              <div className="stat-tile">
                <p className="eyebrow">Borç toplamı</p>
                <strong>{formatCurrency(data.accounting_entry.total_debit, data.currency)}</strong>
              </div>
              <div className="stat-tile">
                <p className="eyebrow">Alacak toplamı</p>
                <strong>{formatCurrency(data.accounting_entry.total_credit, data.currency)}</strong>
              </div>
              <div className="stat-tile">
                <p className="eyebrow">Fiş tarihi</p>
                <strong>{data.accounting_entry.entry_date ?? "-"}</strong>
              </div>
            </div>
            <div className="table-shell">
              <table>
                <thead>
                  <tr>
                    <th>Kod</th>
                    <th>Hesap</th>
                    <th>Açıklama</th>
                    <th>Borç</th>
                    <th>Alacak</th>
                  </tr>
                </thead>
                <tbody>
                  {data.accounting_entry.lines.map((line) => (
                    <tr key={line.id}>
                      <td>
                        <span className="status-pill subtle">{line.account_code}</span>
                      </td>
                      <td>{line.account_name}</td>
                      <td>{line.description}</td>
                      <td>{formatCurrency(line.debit, data.currency)}</td>
                      <td>{formatCurrency(line.credit, data.currency)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <p className="muted">
            Bu belge için henüz muhasebe fişi taslağı yok. Fatura veya fiş onaylandığında otomatik
            oluşturulur; irsaliye faturayla eşleşene kadar bekler.
          </p>
        )}
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Muhasebe aktarımı</p>
            <h3>Entegrasyon geçmişi</h3>
          </div>
          <button
            type="button"
            className="ghost-button"
            disabled={isExporting || data.document_status !== "approved"}
            onClick={async () => {
              setExportStatus(null);
              setIsExporting(true);
              try {
                const exportRun = await exportDocumentToAccounting(data.id);
                await refetch();
                setExportStatus(`Aktarım hazırlandı: ${exportRun.provider_name} / ${exportRun.status}`);
              } catch (caught) {
                setExportStatus(caught instanceof Error ? caught.message : "Aktarım başlatılamadı.");
              } finally {
                setIsExporting(false);
              }
            }}
          >
            {isExporting ? "Hazırlanıyor..." : "Muhasebeye aktar"}
          </button>
        </div>
        <div className="activity-list">
          {data.exports.length ? (
            data.exports.map((item) => (
              <article key={item.id} className="activity-card">
                <div className="activity-card-header">
                  <div>
                    <strong>{item.provider_name}</strong>
                    <p className="muted">{new Date(item.created_at).toLocaleString("tr-TR")}</p>
                  </div>
                  <span className={`status-pill ${item.status === "failed" ? "status-failed" : "status-approved"}`}>
                    {item.status}
                  </span>
                </div>
                <div className="activity-card-grid">
                  <div>
                    <p className="eyebrow">Referans</p>
                    <pre className="log-box">{item.external_reference ?? "-"}</pre>
                  </div>
                  <div>
                    <p className="eyebrow">Sonuç</p>
                    <pre className="log-box">
                      {JSON.stringify(item.response_payload ?? item.error_message ?? "-", null, 2)}
                    </pre>
                  </div>
                </div>
              </article>
            ))
          ) : (
            <p className="muted">Bu belge için henüz entegrasyon kaydı yok.</p>
          )}
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Takip</p>
            <h3>Belge hareketleri</h3>
          </div>
        </div>
        <ActivityFeed items={data.audit_logs} emptyMessage="Bu belge için henüz aktivite kaydı yok." />
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Bildirimler</p>
            <h3>E-posta ve sistem bildirimleri</h3>
          </div>
        </div>
        <div className="activity-list">
          {data.notifications.length ? (
            data.notifications.map((item) => (
              <article key={item.id} className="activity-card">
                <div className="activity-card-header">
                  <div>
                    <strong>{item.notification_type}</strong>
                    <p className="muted">{item.recipient_email}</p>
                  </div>
                  <span className={`status-pill status-${item.status}`}>{item.status}</span>
                </div>
                <div className="activity-card-grid">
                  <div>
                    <p className="eyebrow">Gönderim zamanı</p>
                    <p>{item.sent_at ? new Date(item.sent_at).toLocaleString("tr-TR") : "-"}</p>
                  </div>
                  <div>
                    <p className="eyebrow">Hata</p>
                    <pre className="log-box">{item.error_message ?? "-"}</pre>
                  </div>
                </div>
              </article>
            ))
          ) : (
            <p className="muted">Bu belge için bildirim kaydı yok.</p>
          )}
        </div>
      </section>
    </div>
  );
}

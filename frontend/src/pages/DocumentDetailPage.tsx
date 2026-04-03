import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { useParams } from "react-router-dom";
import { getDocument, reprocessDocument, reviewDocument } from "../lib/api";

type ReviewForm = {
  issue_date: string;
  document_number: string;
  subtotal: number;
  vat_total: number;
  grand_total: number;
  notes: string;
};

function renderPayload(payload: unknown) {
  if (payload == null) {
    return "-";
  }
  if (typeof payload === "string") {
    return payload;
  }
  return JSON.stringify(payload, null, 2);
}

export function DocumentDetailPage() {
  const { id = "1" } = useParams();
  const { data, refetch } = useQuery({ queryKey: ["document", id], queryFn: () => getDocument(id) });
  const { register, handleSubmit, reset } = useForm<ReviewForm>();

  useEffect(() => {
    if (!data) {
      return;
    }
    reset({
      issue_date: data.issue_date ?? "",
      document_number: data.document_number ?? "",
      subtotal: data.subtotal ?? 0,
      vat_total: data.vat_total ?? 0,
      grand_total: data.grand_total ?? 0,
      notes: "",
    });
  }, [data, reset]);

  if (!data) {
    return <p>Yukleniyor...</p>;
  }

  const submit = (action: "approve" | "reject" | "correct_and_approve") =>
    handleSubmit(async (values) => {
      await reviewDocument(data.id, { action, ...values });
      await refetch();
    })();

  return (
    <div className="page-grid">
      <section className="review-grid">
        <section className="panel doc-preview">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Belge</p>
              <h3>Belge onizleme</h3>
            </div>
            <button
              type="button"
              className="ghost-button"
              onClick={async () => {
                await reprocessDocument(data.id);
                await refetch();
              }}
            >
              Yeniden isle
            </button>
          </div>
          <div className="preview-box">
            <p>{data.files[0]?.original_filename ?? "Dosya yok"}</p>
            <small className="muted">{data.files[0]?.storage_path}</small>
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">
            <h3>OCR metni</h3>
          </div>
          <pre className="ocr-box">{data.ocr_text ?? "OCR sonucu bulunamadi."}</pre>
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Elle inceleme</p>
              <h3>Cikarilan alanlar</h3>
            </div>
          </div>
          <form className="stack">
            <label>
              <span>Tarih</span>
              <input type="date" {...register("issue_date")} />
            </label>
            <label>
              <span>Belge No</span>
              <input {...register("document_number")} />
            </label>
            <label>
              <span>Ara Toplam</span>
              <input type="number" step="0.01" {...register("subtotal", { valueAsNumber: true })} />
            </label>
            <label>
              <span>KDV</span>
              <input type="number" step="0.01" {...register("vat_total", { valueAsNumber: true })} />
            </label>
            <label>
              <span>Genel Toplam</span>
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
              <button type="button" className="primary-button" onClick={() => submit("correct_and_approve")}>
                Duzelt ve onayla
              </button>
              <button type="button" className="ghost-button" onClick={() => submit("approve")}>
                Onayla
              </button>
              <button type="button" className="danger-button" onClick={() => submit("reject")}>
                Reddet
              </button>
            </div>
          </form>
        </section>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Takip</p>
            <h3>Belge aktivitesi</h3>
          </div>
        </div>
        <div className="activity-list">
          {data.audit_logs.length ? (
            data.audit_logs.map((item) => (
              <article key={item.id} className="activity-card">
                <div className="activity-card-header">
                  <div>
                    <strong>{item.action_code}</strong>
                    <p className="muted">
                      {item.user_name ?? item.user_email ?? "Sistem"} - {new Date(item.created_at).toLocaleString("tr-TR")}
                    </p>
                  </div>
                </div>
                <div className="activity-card-grid">
                  <div>
                    <p className="eyebrow">Oncesi</p>
                    <pre className="log-box">{renderPayload(item.before)}</pre>
                  </div>
                  <div>
                    <p className="eyebrow">Sonrasi</p>
                    <pre className="log-box">{renderPayload(item.after)}</pre>
                  </div>
                </div>
              </article>
            ))
          ) : (
            <p className="muted">Bu belge icin henuz aktivite kaydi yok.</p>
          )}
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Bildirimler</p>
            <h3>Mail ve sistem bildirimleri</h3>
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
                    <p className="eyebrow">Gonderim Zamani</p>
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
            <p className="muted">Bu belge icin bildirim kaydi yok.</p>
          )}
        </div>
      </section>
    </div>
  );
}

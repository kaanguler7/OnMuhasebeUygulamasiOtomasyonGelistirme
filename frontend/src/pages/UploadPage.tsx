import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getJobStatus, uploadDocument } from "../lib/api";
import { belgeDurumuEtiketi } from "../lib/labels";

const FINAL_DOCUMENT_STATUSES = new Set(["approved", "needs_review", "rejected", "failed"]);

export function UploadPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [documentId, setDocumentId] = useState<number | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  const { data: jobStatus } = useQuery({
    queryKey: ["job-status", documentId],
    queryFn: () => getJobStatus(documentId as number),
    enabled: documentId !== null,
    refetchInterval: (query) => {
      const status = query.state.data?.document_status;
      if (!status) {
        return 1500;
      }
      return FINAL_DOCUMENT_STATUSES.has(status) ? false : 1500;
    },
  });

  useEffect(() => {
    if (!jobStatus) {
      return;
    }
    if (jobStatus.document_status === "failed") {
      setError(jobStatus.last_error ?? "Belge işlenirken hata oluştu.");
      setMessage(null);
      return;
    }
    if (jobStatus.document_status === "approved") {
      setError(null);
      setMessage("Belge başarıyla işlendi ve onaylandı.");
      return;
    }
    if (jobStatus.document_status === "needs_review") {
      setError(null);
      setMessage("Belge işlendi. Manuel inceleme gerekiyor.");
      return;
    }
    setError(null);
    setMessage("Belge işleniyor. Durum kartları otomatik güncelleniyor.");
  }, [jobStatus]);

  return (
    <div className="page-grid upload-page-grid">
      <section className="hero-card upload-hero">
        <div>
          <p className="eyebrow">Tek adım yükleme</p>
          <h2>Fiş veya faturayı bırak, sistem geri kalanını yapsın.</h2>
          <p className="muted">
            Yükle, OCR çalışsın, extraction tamamlansın ve gerekiyorsa belge otomatik inceleme
            kuyruğuna düşsün.
          </p>
        </div>
        <div className="hero-spotlight">
          <span className="eyebrow">Desteklenen formatlar</span>
          <strong>PDF, PNG, JPG</strong>
          <p className="muted">Tek belge yükleyip sonucu aynı ekranda takip edebilirsin.</p>
        </div>
      </section>

      <section className="panel section-panel upload-panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Belge seçimi</p>
            <h3>Akıllı yükleme alanı</h3>
          </div>
        </div>
        <label className="dropzone">
          <input
            type="file"
            accept=".pdf,.png,.jpg,.jpeg"
            onChange={(event) => {
              setSelectedFile(event.target.files?.[0] ?? null);
              setMessage(null);
              setError(null);
              setDocumentId(null);
            }}
          />
          <div className="dropzone-copy">
            <strong>{selectedFile ? selectedFile.name : "Belgeyi buraya bırak veya dosya seç"}</strong>
            <span className="muted">Seçilen dosya tek tıkla yüklenir ve işlem başlatılır.</span>
          </div>
        </label>
        <div className="button-row">
          <button
            className="primary-button inline-button"
            disabled={!selectedFile || isUploading}
            onClick={async () => {
              if (!selectedFile) {
                return;
              }
              setIsUploading(true);
              setError(null);
              setMessage(null);
              setDocumentId(null);
              try {
                const response = await uploadDocument(selectedFile, true);
                setDocumentId(response.document_id);
                if (response.job?.status === "failed") {
                  setError(response.job.error ?? "Belge işlenemedi.");
                  return;
                }
                if (response.job?.status === "completed") {
                  setMessage("Belge yüklendi ve işleme alındı.");
                  return;
                }
                setMessage("Belge yüklendi. İşlem durumu takip ediliyor.");
              } catch (uploadError) {
                setError(uploadError instanceof Error ? uploadError.message : "Belge yüklenemedi.");
              } finally {
                setIsUploading(false);
              }
            }}
          >
            {isUploading ? "Yükleniyor..." : "Yükle ve işle"}
          </button>
          {documentId ? (
            <Link className="ghost-button inline-button" to={`/documents/${documentId}`}>
              Belge detayını aç
            </Link>
          ) : null}
        </div>
        {message ? <p className="success-text">{message}</p> : null}
        {error ? <p className="error-text">{error}</p> : null}
      </section>

      <section className="panel section-panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Durum izleme</p>
            <h3>Belge işleme akışı</h3>
          </div>
        </div>
        <div className="job-status-grid">
          <div className="stat-tile">
            <span className="detail-label">Belge durumu</span>
            <strong>{jobStatus ? belgeDurumuEtiketi(jobStatus.document_status) : "-"}</strong>
          </div>
          <div className="stat-tile">
            <span className="detail-label">OCR</span>
            <strong>{jobStatus?.ocr_status ?? "-"}</strong>
          </div>
          <div className="stat-tile">
            <span className="detail-label">Extraction</span>
            <strong>{jobStatus?.extraction_status ?? "-"}</strong>
          </div>
          <div className="stat-tile">
            <span className="detail-label">Review</span>
            <strong>{jobStatus?.review_status ?? "-"}</strong>
          </div>
        </div>
      </section>
    </div>
  );
}

import { useState } from "react";
import { Link } from "react-router-dom";
import { scanDocument, uploadDocument } from "../lib/api";

export function UploadPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [documentId, setDocumentId] = useState<number | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isScanning, setIsScanning] = useState(false);

  return (
    <section className="panel upload-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Belge Yukleme</p>
          <h2>PDF ve gorsel dosyalari</h2>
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
        <span>{selectedFile ? selectedFile.name : "Belgeyi buraya birak veya dosya sec"}</span>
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
              const response = await uploadDocument(selectedFile, false);
              setDocumentId(response.document_id);
              setMessage(`Belge yuklendi. Kimlik No: ${response.document_id}. Simdi Tara butonuna basabilirsiniz.`);
            } catch (uploadError) {
              setError(uploadError instanceof Error ? uploadError.message : "Belge yuklenemedi.");
            } finally {
              setIsUploading(false);
            }
          }}
        >
          {isUploading ? "Yukleniyor..." : "Belgeyi Yukle"}
        </button>

        <button
          className="ghost-button inline-button"
          disabled={!documentId || isScanning}
          onClick={async () => {
            if (!documentId) {
              return;
            }
            setIsScanning(true);
            setError(null);
            setMessage(null);
            try {
              const response = await scanDocument(documentId);
              if (response.job?.status === "failed") {
                setError(response.job.error ?? "Tarama sirasinda hata olustu.");
                return;
              }
              setMessage(`Belge tarandi. Kimlik No: ${documentId}`);
            } catch (scanError) {
              setError(scanError instanceof Error ? scanError.message : "Belge taranamadi.");
            } finally {
              setIsScanning(false);
            }
          }}
        >
          {isScanning ? "Taraniyor..." : "Tara"}
        </button>
      </div>
      {message ? <p className="success-text">{message}</p> : null}
      {error ? <p className="error-text">{error}</p> : null}
      {documentId ? (
        <Link className="ghost-button inline-button" to={`/documents/${documentId}`}>
          Belge detayina git
        </Link>
      ) : null}
    </section>
  );
}

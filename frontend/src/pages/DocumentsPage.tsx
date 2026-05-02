import { useDeferredValue, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getChartAccounts, getDocuments } from "../lib/api";
import { formatCurrency, formatDate, formatPercent } from "../lib/format";
import { belgeDurumuEtiketi, belgeTuruEtiketi } from "../lib/labels";
import { useDebouncedValue } from "../lib/useDebouncedValue";

export function DocumentsPage() {
  const [search, setSearch] = useState("");
  const [documentStatus, setDocumentStatus] = useState("");
  const [documentType, setDocumentType] = useState("");
  const [accountCode, setAccountCode] = useState("");
  const deferredSearch = useDeferredValue(search);
  const debouncedSearch = useDebouncedValue(deferredSearch.trim(), 260);
  const normalizedSearch = debouncedSearch.length >= 3 ? debouncedSearch : "";

  const { data } = useQuery({
    queryKey: ["documents", normalizedSearch, documentStatus, documentType, accountCode],
    queryFn: () =>
      getDocuments({
        search: normalizedSearch || undefined,
        document_status: documentStatus || undefined,
        document_type: documentType || undefined,
        account_code: accountCode || undefined,
      }),
  });
  const { data: chartAccounts = [] } = useQuery({
    queryKey: ["chart-accounts"],
    queryFn: () => getChartAccounts(),
  });

  if (!data) {
    return <p>Yükleniyor...</p>;
  }

  return (
    <section className="panel section-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Canlı belge tarama</p>
          <h2>Belgeleriniz artık daha hızlı taranıyor</h2>
          <p className="muted">
            Arama kutusu 3 harften sonra AJAX ile canlı filtre uygular. Durum ve tür seçimleri anında
            listeye yansır.
          </p>
        </div>
        <Link className="primary-button inline-button" to="/documents/upload">
          Belge yükle
        </Link>
      </div>

      <div className="filter-shell">
        <label className="filter-card filter-card-wide">
          <span>Belge veya cari ara</span>
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Belge no, cari ünvanı veya vergi no"
          />
          <small className="muted">
            {search.trim().length > 0 && search.trim().length < 3
              ? "Canlı sonuç için en az 3 harf yaz."
              : "Arama 3 harften sonra canlı çalışır."}
          </small>
        </label>
        <label className="filter-card">
          <span>Durum</span>
          <select value={documentStatus} onChange={(event) => setDocumentStatus(event.target.value)}>
            <option value="">Tüm durumlar</option>
            <option value="uploaded">Yüklendi</option>
            <option value="processing">İşleniyor</option>
            <option value="needs_review">İnceleme bekliyor</option>
            <option value="approved">Onaylandı</option>
            <option value="rejected">Reddedildi</option>
            <option value="failed">Başarısız</option>
          </select>
        </label>
        <label className="filter-card">
          <span>Tür</span>
          <select value={documentType} onChange={(event) => setDocumentType(event.target.value)}>
            <option value="">Tüm türler</option>
            <option value="receipt">Fiş</option>
            <option value="invoice">Fatura</option>
            <option value="delivery_note">İrsaliye</option>
          </select>
        </label>
        <label className="filter-card">
          <span>Hesap kodu</span>
          <input
            list="chart-account-codes"
            value={accountCode}
            onChange={(event) => setAccountCode(event.target.value.trim())}
            placeholder="770, 320, 320.01.000001"
          />
          <datalist id="chart-account-codes">
            {chartAccounts.map((account) => (
              <option key={account.code} value={account.code}>
                {account.name}
              </option>
            ))}
          </datalist>
        </label>
        <div className="filter-card filter-action-card">
          <span>Sonuç</span>
          <strong>{data.length} belge</strong>
          <button
            type="button"
            className="ghost-button inline-button"
            onClick={() => {
              setSearch("");
              setDocumentStatus("");
              setDocumentType("");
              setAccountCode("");
            }}
          >
            Temizle
          </button>
        </div>
      </div>

      <div className="document-card-list">
        {data.length ? (
          data.map((row) => (
            <Link key={row.id} to={`/documents/${row.id}`} className="document-card">
              <div className="document-card-top">
                <div>
                  <div className="document-card-tags">
                    <span className="status-pill subtle">#{row.id}</span>
                    <span className={`status-pill status-${row.document_status}`}>
                      {belgeDurumuEtiketi(row.document_status)}
                    </span>
                  </div>
                  <strong>{row.document_number ?? "Belge numarası yok"}</strong>
                  <p className="muted">{row.counterparty_name ?? "Cari eşleşmesi yok"}</p>
                </div>
                <div className="document-card-amount">
                  <strong>{formatCurrency(row.grand_total, row.currency)}</strong>
                  <span>{formatDate(row.issue_date ?? row.created_at)}</span>
                </div>
              </div>
              <div className="document-card-bottom">
                <div className="document-meta-row">
                  <span className="detail-label">Tür</span>
                  <strong>{belgeTuruEtiketi(row.document_type)}</strong>
                </div>
                <div className="document-meta-row">
                  <span className="detail-label">Güven skoru</span>
                  <strong>{formatPercent((row.confidence_score ?? 0) * 100, 0)}</strong>
                </div>
                <div className="document-meta-row">
                  <span className="detail-label">Yüklenme</span>
                  <strong>{formatDate(row.created_at)}</strong>
                </div>
                <div className="document-meta-row account-code-row">
                  <span className="detail-label">Hesaplar</span>
                  <strong>{row.account_codes.length ? row.account_codes.join(", ") : "-"}</strong>
                </div>
              </div>
            </Link>
          ))
        ) : (
          <div className="empty-state">
            <strong>Eşleşen belge bulunamadı.</strong>
            <p className="muted">Filtreleri temizleyip tekrar deneyin veya yeni belge yükleyin.</p>
          </div>
        )}
      </div>
    </section>
  );
}

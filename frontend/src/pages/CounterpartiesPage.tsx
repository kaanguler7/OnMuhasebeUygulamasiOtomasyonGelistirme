import { useDeferredValue, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getCounterparties } from "../lib/api";
import { formatCurrency, formatDate } from "../lib/format";
import { cariTipiEtiketi, hareketYonuEtiketi } from "../lib/labels";
import { useDebouncedValue } from "../lib/useDebouncedValue";

export function CounterpartiesPage() {
  const [search, setSearch] = useState("");
  const [counterpartyType, setCounterpartyType] = useState("");
  const [accountCode, setAccountCode] = useState("");
  const deferredSearch = useDeferredValue(search);
  const deferredAccountCode = useDeferredValue(accountCode);
  const debouncedSearch = useDebouncedValue(deferredSearch.trim(), 260);
  const debouncedAccountCode = useDebouncedValue(deferredAccountCode.trim(), 260);
  const normalizedSearch = debouncedSearch.length >= 3 ? debouncedSearch : "";
  const normalizedAccountCode = debouncedAccountCode;

  const { data } = useQuery({
    queryKey: ["counterparties", normalizedSearch, counterpartyType, normalizedAccountCode],
    queryFn: () =>
      getCounterparties({
        search: normalizedSearch || undefined,
        counterparty_type: counterpartyType || undefined,
        account_code: normalizedAccountCode || undefined,
      }),
  });

  if (!data) {
    return <p>Yükleniyor...</p>;
  }

  const clearFilters = () => {
    setSearch("");
    setCounterpartyType("");
    setAccountCode("");
  };

  return (
    <section className="panel section-panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Cari hesap kontrolü</p>
          <h2>Müşteri ve tedarikçiler</h2>
          <p className="muted">
            Ünvan, vergi numarası, iletişim bilgisi veya muavin hesap koduyla cari kartları kontrol edin.
          </p>
        </div>
      </div>

      <div className="filter-shell counterparty-filter-shell">
        <label className="filter-card filter-card-wide">
          <span>Cari, vergi no veya kod ara</span>
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Örnek: ABC, 320.01..."
          />
          <small className="muted">
            {search.trim().length > 0 && search.trim().length < 3
              ? "Canlı sonuç için en az 3 harf yaz."
              : "Muavin hesap koduyla da arama yapılır."}
          </small>
        </label>
        <label className="filter-card">
          <span>Cari tipi</span>
          <select value={counterpartyType} onChange={(event) => setCounterpartyType(event.target.value)}>
            <option value="">Tümü</option>
            <option value="customer">Müşteri</option>
            <option value="vendor">Tedarikçi</option>
            <option value="mixed">Karma</option>
          </select>
        </label>
        <label className="filter-card">
          <span>Hesap kodu</span>
          <input
            value={accountCode}
            onChange={(event) => setAccountCode(event.target.value)}
            placeholder="120, 320, 320.01..."
          />
        </label>
        <div className="filter-card filter-action-card">
          <span>Bulunan kart</span>
          <strong>{data.length}</strong>
          <button type="button" className="ghost-button inline-button" onClick={clearFilters}>
            Temizle
          </button>
        </div>
      </div>

      <div className="counterparty-card-list">
        {data.length ? (
          data.map((item) => (
            <Link key={item.id} to={`/counterparties/${item.id}`} className="counterparty-card">
              <div className="counterparty-card-copy">
                <div className="counterparty-title-row">
                  <strong>{item.legal_name}</strong>
                  <span className="status-pill subtle">
                    {item.counterparty_type_label || cariTipiEtiketi(item.counterparty_type)}
                  </span>
                </div>
                <p className="muted">{item.tax_office ?? "Vergi dairesi yok"}</p>
                <div className="document-card-tags">
                  {item.accounts.length ? (
                    item.accounts.map((account) => (
                      <span key={account.code} className="status-pill subtle">
                        {account.code}
                      </span>
                    ))
                  ) : (
                    <span className="status-pill subtle">Muavin hesap yok</span>
                  )}
                </div>
                <div className="counterparty-card-facts">
                  <span>{item.document_count} belge</span>
                  <span>{item.unpaid_document_count} açık hareket</span>
                  <span>Son: {formatDate(item.last_document_date)}</span>
                </div>
              </div>
              <div className="counterparty-card-meta">
                <span className="detail-label">Açık bakiye</span>
                <strong>{formatCurrency(item.open_balance)}</strong>
                <span className="muted">
                  {item.open_balance_direction ? hareketYonuEtiketi(item.open_balance_direction) : "Hareket yok"}
                </span>
                <span className="detail-label">Vergi No</span>
                <strong>{item.tax_id ?? "-"}</strong>
              </div>
            </Link>
          ))
        ) : (
          <div className="empty-state">
            <strong>Eşleşen cari bulunamadı.</strong>
            <p className="muted">Arama veya filtreleri değiştirip tekrar deneyin.</p>
          </div>
        )}
      </div>
    </section>
  );
}

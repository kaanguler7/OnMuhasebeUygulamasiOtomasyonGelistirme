import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { getCounterparty } from "../lib/api";
import { formatCurrency, formatDate } from "../lib/format";
import {
  belgeDurumuEtiketi,
  belgeTuruEtiketi,
  cariTipiEtiketi,
  hareketYonuEtiketi,
  odemeDurumuEtiketi,
} from "../lib/labels";

export function CounterpartyDetailPage() {
  const { id = "1" } = useParams();
  const { data } = useQuery({ queryKey: ["counterparty", id], queryFn: () => getCounterparty(id) });
  if (!data) {
    return <p>Yükleniyor...</p>;
  }

  const balanceDirection = data.open_balance_direction
    ? hareketYonuEtiketi(data.open_balance_direction)
    : "Hareket yok";

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Cari Detay</p>
            <h2>{data.legal_name}</h2>
            <p className="muted">{data.counterparty_type_label || cariTipiEtiketi(data.counterparty_type)}</p>
          </div>
          <div className="balance-pill">
            {balanceDirection}: {formatCurrency(data.open_balance)}
          </div>
        </div>
        <div className="detail-grid">
          <div>
            <span className="detail-label">Vergi No</span>
            <strong>{data.tax_id ?? "-"}</strong>
          </div>
          <div>
            <span className="detail-label">Vergi Dairesi</span>
            <strong>{data.tax_office ?? "-"}</strong>
          </div>
          <div>
            <span className="detail-label">E-posta</span>
            <strong>{data.email ?? "-"}</strong>
          </div>
          <div>
            <span className="detail-label">Telefon</span>
            <strong>{data.phone ?? "-"}</strong>
          </div>
          <div>
            <span className="detail-label">Muavin Hesap</span>
            <strong>{data.accounts.map((account) => account.code).join(", ") || "-"}</strong>
          </div>
          <div>
            <span className="detail-label">Ana Hesap</span>
            <strong>{data.accounts.map((account) => account.parent_code).join(", ") || "-"}</strong>
          </div>
          <div>
            <span className="detail-label">Belge Sayısı</span>
            <strong>{data.document_count}</strong>
          </div>
          <div>
            <span className="detail-label">Son Belge</span>
            <strong>{formatDate(data.last_document_date)}</strong>
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h3>Son belgeler</h3>
          <span className="status-pill subtle">{data.recent_documents.length}</span>
        </div>
        <div className="list-grid">
          {data.recent_documents.length ? (
            data.recent_documents.map((document) => (
              <Link key={document.id} to={`/documents/${document.id}`} className="list-row counterparty-document-row">
                <div>
                  <strong>{document.document_number ?? `Belge #${document.id}`}</strong>
                  <p className="muted">
                    {belgeTuruEtiketi(document.document_type)} · {formatDate(document.issue_date)}
                  </p>
                  <div className="document-card-tags">
                    {document.account_codes.map((accountCode) => (
                      <span key={accountCode} className="status-pill subtle">
                        {accountCode}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="counterparty-card-meta">
                  <span className={`status-pill status-${document.document_status}`}>
                    {belgeDurumuEtiketi(document.document_status)}
                  </span>
                  <strong>{formatCurrency(document.grand_total, document.currency)}</strong>
                </div>
              </Link>
            ))
          ) : (
            <div className="empty-state">
              <strong>Bu cariye bağlı belge yok.</strong>
              <p className="muted">Fiş, fatura veya irsaliye işlendiğinde burada görünür.</p>
            </div>
          )}
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h3>Açık hareketler</h3>
          <span className="status-pill subtle">{data.unpaid_document_count}</span>
        </div>
        <div className="list-grid">
          {data.movements.length ? (
            data.movements.map((movement) => (
              <div key={movement.id} className="list-row counterparty-movement-row">
                <div>
                  <strong>{hareketYonuEtiketi(movement.direction)}</strong>
                  <p className="muted">
                    {movement.source_document_id ? (
                      <Link to={`/documents/${movement.source_document_id}`}>
                        {movement.document_number ?? `Belge #${movement.source_document_id}`}
                      </Link>
                    ) : (
                      "Belgesiz hareket"
                    )}
                    {" · "}
                    {formatDate(movement.document_date)}
                  </p>
                </div>
                <div>
                  <span className="detail-label">Vade</span>
                  <strong>{formatDate(movement.due_date)}</strong>
                </div>
                <div className="counterparty-card-meta">
                  <strong>{formatCurrency(movement.amount, movement.currency)}</strong>
                  <span className="muted">{odemeDurumuEtiketi(movement.payment_status)}</span>
                </div>
              </div>
            ))
          ) : (
            <div className="empty-state">
              <strong>Açık hareket yok.</strong>
              <p className="muted">Onaylı belgelerden oluşan borç/alacak hareketleri burada izlenir.</p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

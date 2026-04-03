import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { getCounterparty } from "../lib/api";
import { hareketYonuEtiketi, odemeDurumuEtiketi } from "../lib/labels";

export function CounterpartyDetailPage() {
  const { id = "1" } = useParams();
  const { data } = useQuery({ queryKey: ["counterparty", id], queryFn: () => getCounterparty(id) });
  if (!data) {
    return <p>Yükleniyor...</p>;
  }

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Cari Detay</p>
            <h2>{data.legal_name}</h2>
          </div>
          <div className="balance-pill">{data.open_balance} TL</div>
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
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h3>Açık hareketler</h3>
        </div>
        <div className="list-grid">
          {data.movements.map((movement) => (
            <div key={movement.id} className="list-row">
              <span>{hareketYonuEtiketi(movement.direction)}</span>
              <span>{movement.due_date ?? "-"}</span>
              <div>
                <strong>{movement.amount} TL</strong>
                <div className="muted">{odemeDurumuEtiketi(movement.payment_status)}</div>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

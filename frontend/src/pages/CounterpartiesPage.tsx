import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getCounterparties } from "../lib/api";

export function CounterpartiesPage() {
  const { data } = useQuery({ queryKey: ["counterparties"], queryFn: getCounterparties });
  if (!data) {
    return <p>Yükleniyor...</p>;
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Cari Kartlar</p>
          <h2>Müşteri ve tedarikçiler</h2>
        </div>
      </div>
      <div className="list-grid">
        {data.map((item) => (
          <Link key={item.id} to={`/counterparties/${item.id}`} className="list-row">
            <span>{item.legal_name}</span>
            <span>{item.tax_id ?? "Vergi no yok"}</span>
            <strong>{item.tax_office ?? "-"}</strong>
          </Link>
        ))}
      </div>
    </section>
  );
}

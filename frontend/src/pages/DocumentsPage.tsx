import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getDocuments } from "../lib/api";
import { belgeDurumuEtiketi, belgeTuruEtiketi } from "../lib/labels";

export function DocumentsPage() {
  const { data } = useQuery({ queryKey: ["documents"], queryFn: getDocuments });
  if (!data) {
    return <p>Yükleniyor...</p>;
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Belge Listesi</p>
          <h2>Fiş, fatura ve irsaliyeler</h2>
        </div>
        <Link className="primary-button inline-button" to="/documents/upload">
          Belge yükle
        </Link>
      </div>
      <div className="table-shell">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Tür</th>
              <th>Durum</th>
              <th>Tarih</th>
              <th>Belge No</th>
              <th>Cari</th>
              <th>Toplam</th>
              <th>Güven Skoru</th>
            </tr>
          </thead>
          <tbody>
            {data.map((row) => (
              <tr key={row.id}>
                <td>
                  <Link to={`/documents/${row.id}`}>#{row.id}</Link>
                </td>
                <td>{belgeTuruEtiketi(row.document_type)}</td>
                <td>
                  <span className={`status-pill status-${row.document_status}`}>
                    {belgeDurumuEtiketi(row.document_status)}
                  </span>
                </td>
                <td>{row.issue_date ?? "-"}</td>
                <td>{row.document_number ?? "-"}</td>
                <td>{row.counterparty_name ?? "-"}</td>
                <td>{row.grand_total ? `${row.grand_total} ${row.currency}` : "-"}</td>
                <td>{row.confidence_score ?? "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

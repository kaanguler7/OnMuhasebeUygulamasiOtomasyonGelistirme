import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getDashboardSummary } from "../lib/api";

export function DashboardPage() {
  const { data } = useQuery({ queryKey: ["dashboard"], queryFn: getDashboardSummary });
  if (!data) {
    return <p>Yükleniyor...</p>;
  }

  return (
    <div className="page-grid">
      <section className="hero-card">
        <div>
          <p className="eyebrow">Günlük Operasyon</p>
          <h2>Belge akışınız kontrol altında</h2>
          <p className="muted">
            Otomatik veri çıkarma, inceleme kuyruğu ve cari takibi aynı ekranda.
          </p>
        </div>
        <Link to="/documents/upload" className="primary-button inline-button">
          Yeni belge yükle
        </Link>
      </section>

      <section className="stats-grid">
        <article className="stat-card">
          <span>Bekleyen inceleme</span>
          <strong>{data.pending_review_count}</strong>
        </article>
        <article className="stat-card">
          <span>Hata</span>
          <strong>{data.failed_count}</strong>
        </article>
        <article className="stat-card">
          <span>Bugün yüklenen</span>
          <strong>{data.uploaded_today_count}</strong>
        </article>
      </section>

      <section className="panel">
        <div className="panel-header">
          <h3>Son belgeler</h3>
        </div>
        <div className="list-grid">
          {data.latest_documents.map((item) => (
            <Link key={item.id} to={`/documents/${item.id}`} className="list-row">
              <span>#{item.id}</span>
              <span>{item.document_number ?? "Belge no yok"}</span>
              <strong>{item.grand_total ? `${item.grand_total} TL` : "Tutar yok"}</strong>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}

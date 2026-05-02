import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getDashboardSummary } from "../lib/api";
import { formatCompactNumber, formatCurrency, formatDate, formatPercent } from "../lib/format";
import { belgeDurumuEtiketi, belgeTuruEtiketi } from "../lib/labels";

export function DashboardPage() {
  const { data } = useQuery({ queryKey: ["dashboard"], queryFn: getDashboardSummary });

  if (!data) {
    return <p>Yükleniyor...</p>;
  }

  const approvalRate = data.total_documents ? (data.approved_count / data.total_documents) * 100 : 0;
  const todayKey = new Intl.DateTimeFormat("sv-SE").format(new Date());
  const orderedDailyTotals = [...data.daily_totals].sort(
    (left, right) => new Date(right.date).getTime() - new Date(left.date).getTime(),
  );
  const maxDailyTotal = Math.max(
    ...orderedDailyTotals.map((item) => Math.max(item.income_total, item.expense_total, 1)),
    1,
  );

  return (
    <div className="page-grid dashboard-grid">
      <section className="hero-card dashboard-hero">
        <div className="hero-copy">
          <p className="eyebrow">{data.period_label} finans özeti</p>
          <h2>Gelir, gider ve KDV aynı bakışta.</h2>
          <p className="muted">
            Operasyonun anlık nabzını izleyin, incelemeye düşen belgeleri önceliklendirin ve günlük hacmi
            kaybetmeden yönetin.
          </p>
          <div className="button-row">
            <Link to="/documents/upload" className="primary-button inline-button">
              Yeni belge yükle
            </Link>
            <Link to="/documents" className="ghost-button inline-button">
              Belge operasyonuna git
            </Link>
          </div>
        </div>
        <div className="hero-spotlight">
          <span className="eyebrow">Net akış</span>
          <strong>{formatCurrency(data.net_cashflow)}</strong>
          <p className="muted">Son 30 gündeki onaylı ve işlenen evrak akışı üzerinden hesaplanan operasyon dengesi.</p>
        </div>
      </section>

      <section className="metric-grid">
        <article className="metric-card income">
          <span className="metric-label">Toplam gelir</span>
          <strong>{formatCurrency(data.total_income)}</strong>
          <p className="muted">Fatura ve müşteri hareketlerinden derlenen son 30 gün toplamı.</p>
        </article>
        <article className="metric-card expense">
          <span className="metric-label">Toplam gider</span>
          <strong>{formatCurrency(data.total_expense)}</strong>
          <p className="muted">Fiş ve tedarikçi belgelerinden toplanan son 30 gün çıkışı.</p>
        </article>
        <article className="metric-card neutral">
          <span className="metric-label">Toplam KDV</span>
          <strong>{formatCurrency(data.total_vat)}</strong>
          <p className="muted">Belge satırlarından çıkan vergisel toplam.</p>
        </article>
        <article className="metric-card highlight">
          <span className="metric-label">Onay oranı</span>
          <strong>{formatPercent(approvalRate, 0)}</strong>
          <p className="muted">Toplam belge adedi içindeki onaylı belge payı.</p>
        </article>
      </section>

      <section className="stat-strip">
        <article className="stat-tile">
          <span className="detail-label">İnceleme kuyruğu</span>
          <strong>{formatCompactNumber(data.pending_review_count)}</strong>
        </article>
        <article className="stat-tile">
          <span className="detail-label">Bugün yüklenen</span>
          <strong>{formatCompactNumber(data.uploaded_today_count)}</strong>
        </article>
        <article className="stat-tile">
          <span className="detail-label">Toplam belge</span>
          <strong>{formatCompactNumber(data.total_documents)}</strong>
        </article>
        <article className="stat-tile">
          <span className="detail-label">Ortalama güven</span>
          <strong>{formatPercent(data.average_confidence_score * 100, 0)}</strong>
        </article>
      </section>

      <div className="analytics-grid">
        <section className="panel data-panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Günlük hacim</p>
              <h3>Son 7 gün gelir ve gider akışı</h3>
            </div>
          </div>
          <div className="trend-list trend-list-modern">
            {orderedDailyTotals.map((item) => {
              const incomeWidth =
                item.income_total > 0 ? `${Math.max((item.income_total / maxDailyTotal) * 100, 9)}%` : "0%";
              const expenseWidth =
                item.expense_total > 0 ? `${Math.max((item.expense_total / maxDailyTotal) * 100, 9)}%` : "0%";
              const peakValue = Math.max(item.income_total, item.expense_total);
              const isToday = item.date === todayKey;

              return (
                <article key={item.date} className="trend-card">
                  <div className="trend-header">
                    <div className="trend-date-block">
                      <span className={`status-pill subtle trend-date-pill ${isToday ? "trend-date-pill-today" : ""}`}>
                        {isToday ? "Bugün" : formatDate(item.date)}
                      </span>
                      <strong>{item.document_count} belge</strong>
                    </div>
                    <div className="trend-total-block">
                      <span className="eyebrow">Günün hacmi</span>
                      <strong>{peakValue ? formatCurrency(peakValue) : "Kayıt yok"}</strong>
                    </div>
                  </div>

                  <div className="trend-lane-list">
                    <div className="trend-lane-card">
                      <div className="trend-lane-copy">
                        <span className="trend-lane-label income-text">Gelir</span>
                        <strong>{item.income_total ? formatCurrency(item.income_total) : "0 TL"}</strong>
                      </div>
                      <div className="trend-lane-track">
                        <div className="trend-lane-fill income-bar" style={{ width: incomeWidth }} />
                      </div>
                    </div>

                    <div className="trend-lane-card">
                      <div className="trend-lane-copy">
                        <span className="trend-lane-label expense-text">Gider</span>
                        <strong>{item.expense_total ? formatCurrency(item.expense_total) : "0 TL"}</strong>
                      </div>
                      <div className="trend-lane-track">
                        <div className="trend-lane-fill expense-bar" style={{ width: expenseWidth }} />
                      </div>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </section>

        <section className="panel data-panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Durum dağılımı</p>
              <h3>Operasyon sağlığı</h3>
            </div>
          </div>
          <div className="status-breakdown-list">
            {data.status_breakdown.map((item) => {
              const width = data.total_documents ? `${Math.max((item.count / data.total_documents) * 100, 8)}%` : "8%";
              return (
                <div key={item.code} className="status-breakdown-row">
                  <div className="status-breakdown-copy">
                    <strong>{belgeDurumuEtiketi(item.code)}</strong>
                    <span>{item.count} belge</span>
                  </div>
                  <div className="status-breakdown-meter">
                    <div className={`status-breakdown-fill status-${item.code}`} style={{ width }} />
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      </div>

      <div className="analytics-grid">
        <section className="panel data-panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Cari yoğunluğu</p>
              <h3>En çok belge gelen cariler</h3>
            </div>
            <Link to="/counterparties" className="ghost-button inline-button">
              Tüm cariler
            </Link>
          </div>
          <div className="leaderboard-list">
            {data.top_counterparties.length ? (
              data.top_counterparties.map((counterparty, index) => (
                <Link
                  key={counterparty.id}
                  to={`/counterparties/${counterparty.id}`}
                  className="leaderboard-row"
                >
                  <div className="leaderboard-rank">{String(index + 1).padStart(2, "0")}</div>
                  <div className="leaderboard-copy">
                    <strong>{counterparty.legal_name}</strong>
                    <span>{counterparty.document_count} belge</span>
                  </div>
                  <strong>{formatCurrency(counterparty.total_amount)}</strong>
                </Link>
              ))
            ) : (
              <p className="muted">Dashboard için yeterli cari hareketi henüz yok.</p>
            )}
          </div>
        </section>

        <section className="panel data-panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Son belgeler</p>
              <h3>En son işlenen kayıtlar</h3>
            </div>
            <Link to="/documents" className="ghost-button inline-button">
              Listeyi aç
            </Link>
          </div>
          <div className="dashboard-document-list">
            {data.latest_documents.map((item) => (
              <Link key={item.id} to={`/documents/${item.id}`} className="dashboard-document-card">
                <div className="dashboard-document-copy">
                  <span className="status-pill subtle">{belgeTuruEtiketi(item.document_type)}</span>
                  <strong>{item.document_number ?? `Belge #${item.id}`}</strong>
                  <p className="muted">{item.counterparty_name ?? "Cari eşleşmesi yok"}</p>
                </div>
                <div className="dashboard-document-meta">
                  <span className={`status-pill status-${item.document_status}`}>
                    {belgeDurumuEtiketi(item.document_status)}
                  </span>
                  <strong>{formatCurrency(item.grand_total, item.currency)}</strong>
                  <span>{formatDate(item.issue_date ?? item.created_at)}</span>
                </div>
              </Link>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

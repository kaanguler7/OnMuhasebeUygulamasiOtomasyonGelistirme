import { formatPercent } from "../lib/format";
import type { ConfidenceBreakdown } from "../lib/types";

type ConfidenceBreakdownPanelProps = {
  score: number | null;
  breakdown: ConfidenceBreakdown | null | undefined;
};

function toneClass(status: string): string {
  if (status === "good") {
    return "status-approved";
  }
  if (status === "warning") {
    return "status-needs_review";
  }
  if (status === "critical") {
    return "status-failed";
  }
  return "subtle";
}

export function ConfidenceBreakdownPanel({ score, breakdown }: ConfidenceBreakdownPanelProps) {
  const displayedScore = breakdown?.final_score ?? score;
  const reviewThreshold = breakdown?.review_threshold ?? 0.8;
  const recommendation =
    breakdown?.recommendation ?? ((displayedScore ?? 0) >= reviewThreshold ? "approve" : "needs_review");

  return (
    <section className="confidence-panel">
      <div className="confidence-hero">
        <div className="confidence-hero-copy">
          <p className="eyebrow">Güven skoru</p>
          <strong>{formatPercent((displayedScore ?? 0) * 100, 0)}</strong>
          <p className="muted">
            {breakdown?.summary ??
              "Skor; OCR kalitesi, temel alanların doluluğu, tutar tutarlılığı ve cari eşleşmesine göre hesaplanır."}
          </p>
        </div>
        <div className="confidence-hero-meta">
          <div className="confidence-threshold">
            <span className="detail-label">Manuel kontrol eşiği</span>
            <strong>{formatPercent(reviewThreshold * 100, 0)}</strong>
          </div>
          <span className={`status-pill ${recommendation === "approve" ? "status-approved" : "status-needs_review"}`}>
            {recommendation === "approve" ? "Otomatik işleme uygun" : "Manuel kontrol önerilir"}
          </span>
        </div>
      </div>

      {breakdown?.components?.length ? (
        <div className="confidence-grid">
          {breakdown.components.map((component) => (
            <article key={component.code} className="confidence-card">
              <div className="confidence-card-header">
                <strong>{component.label}</strong>
                <span className={`status-pill ${toneClass(component.status)}`}>
                  {formatPercent(component.score * 100, 0)}
                </span>
              </div>
              <div className="confidence-meter">
                <div
                  className={`confidence-meter-fill ${toneClass(component.status)}`}
                  style={{ width: `${Math.max(component.score * 100, 6)}%` }}
                />
              </div>
              <p className="muted">{component.summary}</p>
              <small className="muted">Toplam etki: {formatPercent(component.weighted_score * 100, 0)}</small>
            </article>
          ))}
        </div>
      ) : null}
    </section>
  );
}

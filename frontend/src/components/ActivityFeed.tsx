import type { ActivityLog } from "../lib/types";
import { hazirlaAktivite } from "../lib/activity";

type ActivityFeedProps = {
  items: ActivityLog[];
  emptyMessage: string;
};

export function ActivityFeed({ items, emptyMessage }: ActivityFeedProps) {
  if (!items.length) {
    return <p className="muted">{emptyMessage}</p>;
  }

  return (
    <div className="activity-list">
      {items.map((item) => {
        const activity = hazirlaAktivite(item);
        return (
          <article key={item.id} className="activity-card">
            <div className="activity-card-header">
              <div className="activity-copy">
                <div className="activity-chip-row">
                  <span className={`status-pill ${activity.toneClass}`}>{activity.title}</span>
                  <span className="status-pill subtle">{activity.entityLabel}</span>
                </div>
                <strong>{activity.summary}</strong>
              </div>
              <div className="muted activity-meta">
                <div>{item.user_name ?? item.user_email ?? "Sistem"}</div>
                <div>{new Date(item.created_at).toLocaleString("tr-TR")}</div>
              </div>
            </div>

            {activity.details.length ? (
              <div className="activity-detail-list">
                {activity.details.map((detail) => (
                  <div key={`${item.id}-${detail.label}`} className="activity-detail-item">
                    <span className="eyebrow">{detail.label}</span>
                    <strong>{detail.value}</strong>
                  </div>
                ))}
              </div>
            ) : null}

            <details className="activity-technical">
              <summary>Teknik kayıt</summary>
              <div className="activity-technical-grid">
                {activity.technicalDetails.map((detail) => (
                  <div key={`${item.id}-${detail.title}`}>
                    <p className="eyebrow">{detail.title}</p>
                    <pre className="log-box">{detail.value}</pre>
                  </div>
                ))}
              </div>
            </details>
          </article>
        );
      })}
    </div>
  );
}

import { useQuery } from "@tanstack/react-query";
import { getActivityLogs } from "../lib/api";

function renderPayload(payload: unknown) {
  if (payload == null) {
    return "-";
  }
  if (typeof payload === "string") {
    return payload;
  }
  return JSON.stringify(payload, null, 2);
}

export function ActivityPage() {
  const { data } = useQuery({ queryKey: ["activity-logs"], queryFn: () => getActivityLogs() });

  if (!data) {
    return <p>Yukleniyor...</p>;
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">Sistem Izleri</p>
          <h2>Aktivite ve log kayitlari</h2>
        </div>
      </div>
      <div className="activity-list">
        {data.length ? (
          data.map((item) => (
            <article key={item.id} className="activity-card">
              <div className="activity-card-header">
                <div>
                  <strong>{item.action_code}</strong>
                  <p className="muted">
                    {item.entity_name} #{item.entity_id}
                  </p>
                </div>
                <div className="muted">
                  <div>{item.user_name ?? item.user_email ?? "Sistem"}</div>
                  <div>{new Date(item.created_at).toLocaleString("tr-TR")}</div>
                </div>
              </div>
              <div className="activity-card-grid">
                <div>
                  <p className="eyebrow">Oncesi</p>
                  <pre className="log-box">{renderPayload(item.before)}</pre>
                </div>
                <div>
                  <p className="eyebrow">Sonrasi</p>
                  <pre className="log-box">{renderPayload(item.after)}</pre>
                </div>
              </div>
            </article>
          ))
        ) : (
          <p className="muted">Henuz aktivite kaydi yok.</p>
        )}
      </div>
    </section>
  );
}

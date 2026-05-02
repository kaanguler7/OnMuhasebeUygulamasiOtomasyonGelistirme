import { useQuery } from "@tanstack/react-query";
import { ActivityFeed } from "../components/ActivityFeed";
import { getActivityLogs } from "../lib/api";

export function ActivityPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["activity-logs"],
    queryFn: () => getActivityLogs(),
  });

  if (isLoading) {
    return <p>Yükleniyor...</p>;
  }

  if (error) {
    return <p className="error-text">{error instanceof Error ? error.message : "Aktivite kayıtları alınamadı."}</p>;
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <p className="eyebrow">İşlem geçmişi</p>
          <h2>Muhasebe hareketleri</h2>
          <p className="muted">
            Sistemde yapılan işlemler teknik kodlar yerine sade açıklamalarla gösterilir.
          </p>
        </div>
      </div>
      <ActivityFeed items={data ?? []} emptyMessage="Henüz gösterilecek işlem kaydı yok." />
    </section>
  );
}

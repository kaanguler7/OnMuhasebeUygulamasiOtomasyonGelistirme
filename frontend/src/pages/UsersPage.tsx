import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { createCompanyUser, getCompanyUsers, getCurrentUser, updateCompanyUser } from "../lib/api";
import { rolEtiketi } from "../lib/labels";

export function UsersPage() {
  const { data, error, refetch, isLoading } = useQuery({
    queryKey: ["company-users"],
    queryFn: getCompanyUsers,
  });
  const { data: currentUser } = useQuery({
    queryKey: ["current-user"],
    queryFn: getCurrentUser,
  });
  const [status, setStatus] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role_code: "operator" as "admin" | "operator",
  });

  if (isLoading) {
    return <p>Yükleniyor...</p>;
  }

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Kullanıcı Yönetimi</p>
            <h2>Şirket kullanıcıları</h2>
          </div>
        </div>
        {error ? (
          <p className="error-text">
            {error instanceof Error ? error.message : "Kullanıcılar yüklenemedi."}
          </p>
        ) : null}
        <div className="list-grid">
          {data?.map((item) => (
            <article key={item.user_id} className="activity-card">
              {(() => {
                const isCurrentUser = currentUser?.id === item.user_id;
                return (
                  <>
              <div className="activity-card-header">
                <div>
                  <strong>{item.full_name}</strong>
                  <p className="muted">{item.email}</p>
                </div>
                <span className={`status-pill ${item.is_active ? "status-approved" : "status-failed"}`}>
                  {item.is_active ? "Aktif" : "Pasif"}
                </span>
              </div>
              <div className="toolbar-grid compact-toolbar">
                <div>
                  <span className="detail-label">Rol</span>
                  <strong>{rolEtiketi(item.role_code)}</strong>
                </div>
                <div>
                  <span className="detail-label">Oluşturma</span>
                  <strong>{new Date(item.created_at).toLocaleDateString("tr-TR")}</strong>
                </div>
                <label>
                  <span>Rol değiştir</span>
                  <select
                    value={item.role_code}
                    disabled={isCurrentUser}
                    onChange={async (event) => {
                      setFormError(null);
                      setStatus(null);
                      try {
                        await updateCompanyUser(item.user_id, {
                          role_code: event.target.value as "admin" | "operator",
                        });
                        await refetch();
                        setStatus(`${item.full_name} rolü güncellendi.`);
                      } catch (caught) {
                        setFormError(caught instanceof Error ? caught.message : "Rol güncellenemedi.");
                      }
                    }}
                  >
                    <option value="admin">Admin</option>
                    <option value="operator">Operatör</option>
                  </select>
                  {isCurrentUser ? <small className="muted">Kendi admin rolÃ¼nÃ¼zÃ¼ bu ekrandan deÄŸiÅŸtiremezsiniz.</small> : null}
                </label>
                <div className="toolbar-actions">
                  <button
                    type="button"
                    className="ghost-button inline-button"
                    disabled={isCurrentUser}
                    onClick={async () => {
                      setFormError(null);
                      setStatus(null);
                      try {
                        await updateCompanyUser(item.user_id, { is_active: !item.is_active });
                        await refetch();
                        setStatus(`${item.full_name} durumu güncellendi.`);
                      } catch (caught) {
                        setFormError(caught instanceof Error ? caught.message : "Durum güncellenemedi.");
                      }
                    }}
                  >
                    {isCurrentUser ? "Aktif oturum" : item.is_active ? "Pasife al" : "Aktif et"}
                  </button>
                </div>
              </div>
                  </>
                );
              })()}
            </article>
          ))}
        </div>
        {status ? <p className="success-text">{status}</p> : null}
        {formError ? <p className="error-text">{formError}</p> : null}
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Yeni Kullanıcı</p>
            <h2>Şirket üyeliği oluştur</h2>
          </div>
        </div>
        <div className="stack">
          <div className="field-grid">
            <label>
              Ad soyad
              <input
                value={form.full_name}
                onChange={(event) => setForm((current) => ({ ...current, full_name: event.target.value }))}
              />
            </label>
            <label>
              E-posta
              <input
                type="email"
                value={form.email}
                onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))}
              />
            </label>
            <label>
              Rol
              <select
                value={form.role_code}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    role_code: event.target.value as "admin" | "operator",
                  }))
                }
              >
                <option value="operator">Operatör</option>
                <option value="admin">Admin</option>
              </select>
            </label>
          </div>
          <label>
            Şifre
            <input
              type="password"
              value={form.password}
              onChange={(event) => setForm((current) => ({ ...current, password: event.target.value }))}
            />
          </label>
          <div className="button-row">
            <button
              type="button"
              className="primary-button inline-button"
              disabled={isSaving}
              onClick={async () => {
                setFormError(null);
                setStatus(null);
                setIsSaving(true);
                try {
                  await createCompanyUser(form);
                  await refetch();
                  setStatus("Kullanıcı oluşturuldu.");
                  setForm({ full_name: "", email: "", password: "", role_code: "operator" });
                } catch (caught) {
                  setFormError(caught instanceof Error ? caught.message : "Kullanıcı oluşturulamadı.");
                } finally {
                  setIsSaving(false);
                }
              }}
            >
              {isSaving ? "Kaydediliyor..." : "Kullanıcı oluştur"}
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}

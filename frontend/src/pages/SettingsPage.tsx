import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getMailSettings, sendTestEmailTo, updateMailSettings } from "../lib/api";
import { postaSaglayicisiEtiketi } from "../lib/labels";

export function SettingsPage() {
  const { data, isLoading, refetch } = useQuery({
    queryKey: ["mail-settings"],
    queryFn: getMailSettings,
  });
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [form, setForm] = useState({
    mail_provider: "console" as "console" | "smtp",
    smtp_host: "localhost",
    smtp_port: "1025",
    smtp_username: "",
    smtp_password: "",
    clear_smtp_password: false,
    smtp_sender: "noreply@example.com",
    smtp_use_tls: false,
    smtp_use_ssl: false,
    test_recipient: "admin@example.com",
  });

  useEffect(() => {
    if (!data) {
      return;
    }
    setForm((current) => ({
      ...current,
      mail_provider: data.mail_provider,
      smtp_host: data.smtp_host,
      smtp_port: String(data.smtp_port),
      smtp_username: data.smtp_username ?? "",
      smtp_password: "",
      clear_smtp_password: false,
      smtp_sender: data.smtp_sender,
      smtp_use_tls: data.smtp_use_tls,
      smtp_use_ssl: data.smtp_use_ssl,
      test_recipient: data.default_test_recipient,
    }));
  }, [data]);

  if (isLoading) {
    return <p>Yükleniyor...</p>;
  }

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Sistem Ayarları</p>
            <h2>OCR, LLM ve SMTP</h2>
          </div>
        </div>
        <div className="settings-grid">
          <article className="settings-card">
            <h3>OCR</h3>
            <p className="muted">Varsayılan: PaddleOCR, yedek: Mistral OCR 2</p>
          </article>
          <article className="settings-card">
            <h3>LLM</h3>
            <p className="muted">OpenAI, Mistral ve kurallı çözüm seçenekleri arka uç tarafında aktif.</p>
          </article>
          <article className="settings-card">
            <h3>SMTP</h3>
            <p className="muted">
              Aktif sağlayıcı: <strong>{postaSaglayicisiEtiketi(data?.mail_provider ?? "console")}</strong>
            </p>
            <p className="muted">
              Kayıtlı şifre: <strong>{data?.smtp_password_set ? "Var" : "Yok"}</strong>
            </p>
          </article>
        </div>
        <div className="settings-form-card stack">
          <div className="panel-header">
            <div>
              <h3>SMTP Yapılandırma</h3>
              <p className="muted">Değişiklikler backend/.env dosyasına kaydedilir ve hemen kullanılır.</p>
            </div>
          </div>
          <div className="field-grid">
            <label>
              Posta sağlayıcısı
              <select
                value={form.mail_provider}
                onChange={(event) => setForm((current) => ({ ...current, mail_provider: event.target.value as "console" | "smtp" }))}
              >
                <option value="console">Konsol</option>
                <option value="smtp">SMTP</option>
              </select>
            </label>
            <label>
              SMTP sunucusu
              <input
                value={form.smtp_host}
                onChange={(event) => setForm((current) => ({ ...current, smtp_host: event.target.value }))}
                placeholder="smtp.gmail.com"
              />
            </label>
            <label>
              SMTP bağlantı noktası
              <input
                value={form.smtp_port}
                onChange={(event) => setForm((current) => ({ ...current, smtp_port: event.target.value }))}
                placeholder="587"
              />
            </label>
            <label>
              Kullanıcı adı
              <input
                value={form.smtp_username}
                onChange={(event) => setForm((current) => ({ ...current, smtp_username: event.target.value }))}
                placeholder="ornek@firma.com"
              />
            </label>
            <label>
              Gönderen adresi
              <input
                value={form.smtp_sender}
                onChange={(event) => setForm((current) => ({ ...current, smtp_sender: event.target.value }))}
                placeholder="noreply@firma.com"
              />
            </label>
            <label>
              Test alıcısı
              <input
                value={form.test_recipient}
                onChange={(event) => setForm((current) => ({ ...current, test_recipient: event.target.value }))}
                placeholder="admin@firma.com"
              />
            </label>
          </div>
          <label>
            SMTP şifresi
            <input
              type="password"
              value={form.smtp_password}
              onChange={(event) =>
                setForm((current) => ({
                  ...current,
                  smtp_password: event.target.value,
                  clear_smtp_password: false,
                }))
              }
              placeholder={data?.smtp_password_set ? "Değiştirmek için yeni şifre gir" : "SMTP şifresi"}
            />
          </label>
          <div className="checkbox-row">
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={form.clear_smtp_password}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    clear_smtp_password: event.target.checked,
                    smtp_password: event.target.checked ? "" : current.smtp_password,
                  }))
                }
              />
              Kayıtlı şifreyi temizle
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={form.smtp_use_tls}
                onChange={(event) => setForm((current) => ({ ...current, smtp_use_tls: event.target.checked }))}
              />
              STARTTLS kullan
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={form.smtp_use_ssl}
                onChange={(event) => setForm((current) => ({ ...current, smtp_use_ssl: event.target.checked }))}
              />
              SSL kullan
            </label>
          </div>
          <div className="button-row">
            <button
              className="primary-button inline-button"
              disabled={isSaving}
              onClick={async () => {
                setError(null);
                setStatus(null);
                setIsSaving(true);
                try {
                  const saved = await updateMailSettings({
                    mail_provider: form.mail_provider,
                    smtp_host: form.smtp_host,
                    smtp_port: Number(form.smtp_port),
                    smtp_username: form.smtp_username || null,
                    smtp_password: form.smtp_password || undefined,
                    clear_smtp_password: form.clear_smtp_password,
                    smtp_sender: form.smtp_sender,
                    smtp_use_tls: form.smtp_use_tls,
                    smtp_use_ssl: form.smtp_use_ssl,
                  });
                  await refetch();
                  setStatus(`Ayarlar kaydedildi. Aktif sağlayıcı: ${postaSaglayicisiEtiketi(saved.mail_provider)}`);
                  setForm((current) => ({ ...current, smtp_password: "", clear_smtp_password: false }));
                } catch (caught) {
                  setError(caught instanceof Error ? caught.message : "SMTP ayarları kaydedilemedi.");
                } finally {
                  setIsSaving(false);
                }
              }}
            >
              {isSaving ? "Kaydediliyor..." : "SMTP ayarlarını kaydet"}
            </button>
            <button
              className="ghost-button inline-button"
              disabled={isSending}
              onClick={async () => {
                setError(null);
                setStatus(null);
                setIsSending(true);
                try {
                  const response = await sendTestEmailTo(form.test_recipient);
                  setStatus(response.message);
                } catch (caught) {
                  setError(caught instanceof Error ? caught.message : "Deneme maili gönderilemedi.");
                } finally {
                  setIsSending(false);
                }
              }}
            >
              {isSending ? "Gönderiliyor..." : "Deneme maili gönder"}
            </button>
          </div>
          {status ? <p className="success-text">{status}</p> : null}
          {error ? <p className="error-text">{error}</p> : null}
        </div>
      </section>
    </div>
  );
}

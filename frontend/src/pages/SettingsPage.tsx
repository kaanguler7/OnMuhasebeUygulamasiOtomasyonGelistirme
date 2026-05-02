import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  getIntegrationSettings,
  getMailSettings,
  getSystemSettings,
  sendTestEmailTo,
  updateIntegrationSettings,
  updateMailSettings,
  updateSystemSettings,
} from "../lib/api";
import {
  entegrasyonEtiketi,
  llmSaglayicisiEtiketi,
  ocrSaglayicisiEtiketi,
  postaSaglayicisiEtiketi,
} from "../lib/labels";

export function SettingsPage() {
  const mailQuery = useQuery({ queryKey: ["mail-settings"], queryFn: getMailSettings });
  const systemQuery = useQuery({ queryKey: ["system-settings"], queryFn: getSystemSettings });
  const integrationQuery = useQuery({
    queryKey: ["integration-settings"],
    queryFn: getIntegrationSettings,
  });

  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSavingMail, setIsSavingMail] = useState(false);
  const [isSavingSystem, setIsSavingSystem] = useState(false);
  const [isSavingIntegration, setIsSavingIntegration] = useState(false);
  const [isSending, setIsSending] = useState(false);

  const [mailForm, setMailForm] = useState({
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
  const [systemForm, setSystemForm] = useState({
    ocr_provider: "mock" as "mock" | "openai_vision" | "paddleocr" | "mistral_ocr_2",
    llm_provider: "heuristic" as "heuristic" | "openai" | "mistral",
    openai_model: "gpt-4o-mini",
    mistral_model: "mistral-small-3.2",
    openai_api_key: "",
    clear_openai_api_key: false,
    mistral_api_key: "",
    clear_mistral_api_key: false,
    demo_admin_email: "admin@example.com",
  });
  const [integrationForm, setIntegrationForm] = useState({
    accounting_provider: "none" as "none" | "logo" | "parasut" | "mikro",
    accounting_base_url: "",
    accounting_username: "",
    accounting_company_code: "",
    accounting_auto_export: false,
    accounting_api_key: "",
    clear_accounting_api_key: false,
    accounting_password: "",
    clear_accounting_password: false,
  });

  useEffect(() => {
    if (!mailQuery.data) {
      return;
    }
    setMailForm({
      mail_provider: mailQuery.data.mail_provider,
      smtp_host: mailQuery.data.smtp_host,
      smtp_port: String(mailQuery.data.smtp_port),
      smtp_username: mailQuery.data.smtp_username ?? "",
      smtp_password: "",
      clear_smtp_password: false,
      smtp_sender: mailQuery.data.smtp_sender,
      smtp_use_tls: mailQuery.data.smtp_use_tls,
      smtp_use_ssl: mailQuery.data.smtp_use_ssl,
      test_recipient: mailQuery.data.default_test_recipient,
    });
  }, [mailQuery.data]);

  useEffect(() => {
    if (!systemQuery.data) {
      return;
    }
    setSystemForm({
      ocr_provider: systemQuery.data.ocr_provider,
      llm_provider: systemQuery.data.llm_provider,
      openai_model: systemQuery.data.openai_model,
      mistral_model: systemQuery.data.mistral_model,
      openai_api_key: "",
      clear_openai_api_key: false,
      mistral_api_key: "",
      clear_mistral_api_key: false,
      demo_admin_email: systemQuery.data.demo_admin_email,
    });
  }, [systemQuery.data]);

  useEffect(() => {
    if (!integrationQuery.data) {
      return;
    }
    setIntegrationForm({
      accounting_provider: integrationQuery.data.accounting_provider,
      accounting_base_url: integrationQuery.data.accounting_base_url,
      accounting_username: integrationQuery.data.accounting_username ?? "",
      accounting_company_code: integrationQuery.data.accounting_company_code ?? "",
      accounting_auto_export: integrationQuery.data.accounting_auto_export,
      accounting_api_key: "",
      clear_accounting_api_key: false,
      accounting_password: "",
      clear_accounting_password: false,
    });
  }, [integrationQuery.data]);

  if (mailQuery.isLoading || systemQuery.isLoading || integrationQuery.isLoading) {
    return <p>Yükleniyor...</p>;
  }

  const firstError = mailQuery.error ?? systemQuery.error ?? integrationQuery.error;
  if (firstError) {
    return <p className="error-text">{firstError instanceof Error ? firstError.message : "Ayarlar yüklenemedi."}</p>;
  }

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="panel-header">
          <div>
            <p className="eyebrow">Sistem Ayarları</p>
            <h2>OCR, LLM, entegrasyon ve SMTP</h2>
          </div>
        </div>
        <div className="settings-grid">
          <article className="settings-card">
            <h3>OCR</h3>
            <p className="muted">
              Aktif sağlayıcı: <strong>{ocrSaglayicisiEtiketi(systemQuery.data?.ocr_provider ?? "mock")}</strong>
            </p>
          </article>
          <article className="settings-card">
            <h3>LLM</h3>
            <p className="muted">
              Aktif sağlayıcı: <strong>{llmSaglayicisiEtiketi(systemQuery.data?.llm_provider ?? "heuristic")}</strong>
            </p>
          </article>
          <article className="settings-card">
            <h3>Entegrasyon</h3>
            <p className="muted">
              Muhasebe aktarımı: <strong>{entegrasyonEtiketi(integrationQuery.data?.accounting_provider ?? "none")}</strong>
            </p>
          </article>
        </div>
      </section>

      <section className="panel">
        <div className="settings-form-card stack">
          <div className="panel-header">
            <div>
              <h3>Sistem Yapılandırma</h3>
              <p className="muted">OCR ve LLM sağlayıcı seçimleri ile API anahtarları burada yönetilir.</p>
            </div>
          </div>
          <div className="field-grid">
            <label>
              OCR sağlayıcısı
              <select
                value={systemForm.ocr_provider}
                onChange={(event) =>
                  setSystemForm((current) => ({
                    ...current,
                    ocr_provider: event.target.value as "mock" | "openai_vision" | "paddleocr" | "mistral_ocr_2",
                  }))
                }
              >
                <option value="mock">Mock</option>
                <option value="paddleocr">PaddleOCR</option>
                <option value="openai_vision">OpenAI Vision</option>
                <option value="mistral_ocr_2">Mistral OCR</option>
              </select>
            </label>
            <label>
              LLM sağlayıcısı
              <select
                value={systemForm.llm_provider}
                onChange={(event) =>
                  setSystemForm((current) => ({
                    ...current,
                    llm_provider: event.target.value as "heuristic" | "openai" | "mistral",
                  }))
                }
              >
                <option value="heuristic">Kurallı</option>
                <option value="openai">OpenAI</option>
                <option value="mistral">Mistral</option>
              </select>
            </label>
            <label>
              Demo bildirim adresi
              <input
                type="email"
                value={systemForm.demo_admin_email}
                onChange={(event) =>
                  setSystemForm((current) => ({ ...current, demo_admin_email: event.target.value }))
                }
              />
            </label>
            <label>
              OpenAI model
              <input
                value={systemForm.openai_model}
                onChange={(event) =>
                  setSystemForm((current) => ({ ...current, openai_model: event.target.value }))
                }
              />
            </label>
            <label>
              Mistral model
              <input
                value={systemForm.mistral_model}
                onChange={(event) =>
                  setSystemForm((current) => ({ ...current, mistral_model: event.target.value }))
                }
              />
            </label>
            <div className="settings-card mini-card">
              <p className="muted">
                OpenAI anahtarı: <strong>{systemQuery.data?.openai_api_key_set ? "Var" : "Yok"}</strong>
              </p>
              <p className="muted">
                Mistral anahtarı: <strong>{systemQuery.data?.mistral_api_key_set ? "Var" : "Yok"}</strong>
              </p>
            </div>
          </div>
          {(systemForm.ocr_provider === "openai_vision" || systemForm.llm_provider === "openai") &&
          !systemQuery.data?.openai_api_key_set &&
          !systemForm.openai_api_key ? (
            <p className="error-text">
              Canlı fiş/fatura extraction için OpenAI API anahtarı girmeniz gerekiyor. Anahtar yoksa yüklenen belge
              işleme hatasına düşecektir.
            </p>
          ) : null}
          <label>
            OpenAI API anahtarı
            <input
              type="password"
              value={systemForm.openai_api_key}
              onChange={(event) =>
                setSystemForm((current) => ({
                  ...current,
                  openai_api_key: event.target.value,
                  clear_openai_api_key: false,
                }))
              }
            />
          </label>
          <label>
            Mistral API anahtarı
            <input
              type="password"
              value={systemForm.mistral_api_key}
              onChange={(event) =>
                setSystemForm((current) => ({
                  ...current,
                  mistral_api_key: event.target.value,
                  clear_mistral_api_key: false,
                }))
              }
            />
          </label>
          <div className="checkbox-row">
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={systemForm.clear_openai_api_key}
                onChange={(event) =>
                  setSystemForm((current) => ({
                    ...current,
                    clear_openai_api_key: event.target.checked,
                    openai_api_key: event.target.checked ? "" : current.openai_api_key,
                  }))
                }
              />
              OpenAI anahtarını temizle
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={systemForm.clear_mistral_api_key}
                onChange={(event) =>
                  setSystemForm((current) => ({
                    ...current,
                    clear_mistral_api_key: event.target.checked,
                    mistral_api_key: event.target.checked ? "" : current.mistral_api_key,
                  }))
                }
              />
              Mistral anahtarını temizle
            </label>
          </div>
          <div className="button-row">
            <button
              type="button"
              className="primary-button inline-button"
              disabled={isSavingSystem}
              onClick={async () => {
                setError(null);
                setStatus(null);
                setIsSavingSystem(true);
                try {
                  await updateSystemSettings({
                    ocr_provider: systemForm.ocr_provider,
                    llm_provider: systemForm.llm_provider,
                    openai_model: systemForm.openai_model,
                    mistral_model: systemForm.mistral_model,
                    openai_api_key: systemForm.openai_api_key || undefined,
                    clear_openai_api_key: systemForm.clear_openai_api_key,
                    mistral_api_key: systemForm.mistral_api_key || undefined,
                    clear_mistral_api_key: systemForm.clear_mistral_api_key,
                    demo_admin_email: systemForm.demo_admin_email,
                  });
                  await systemQuery.refetch();
                  setStatus("Sistem ayarları kaydedildi.");
                  setSystemForm((current) => ({
                    ...current,
                    openai_api_key: "",
                    mistral_api_key: "",
                    clear_openai_api_key: false,
                    clear_mistral_api_key: false,
                  }));
                } catch (caught) {
                  setError(caught instanceof Error ? caught.message : "Sistem ayarları kaydedilemedi.");
                } finally {
                  setIsSavingSystem(false);
                }
              }}
            >
              {isSavingSystem ? "Kaydediliyor..." : "Sistem ayarlarını kaydet"}
            </button>
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="settings-form-card stack">
          <div className="panel-header">
            <div>
              <h3>Entegrasyon Ayarları</h3>
              <p className="muted">Logo, Paraşüt veya Mikro gibi hedefler için temel bağlantı ayarları.</p>
            </div>
          </div>
          <div className="field-grid">
            <label>
              Muhasebe sağlayıcısı
              <select
                value={integrationForm.accounting_provider}
                onChange={(event) =>
                  setIntegrationForm((current) => ({
                    ...current,
                    accounting_provider: event.target.value as "none" | "logo" | "parasut" | "mikro",
                  }))
                }
              >
                <option value="none">Yok</option>
                <option value="logo">Logo</option>
                <option value="parasut">Paraşüt</option>
                <option value="mikro">Mikro</option>
              </select>
            </label>
            <label>
              API/Base URL
              <input
                value={integrationForm.accounting_base_url}
                onChange={(event) =>
                  setIntegrationForm((current) => ({
                    ...current,
                    accounting_base_url: event.target.value,
                  }))
                }
              />
            </label>
            <label>
              Kullanıcı adı
              <input
                value={integrationForm.accounting_username}
                onChange={(event) =>
                  setIntegrationForm((current) => ({
                    ...current,
                    accounting_username: event.target.value,
                  }))
                }
              />
            </label>
            <label>
              Şirket kodu
              <input
                value={integrationForm.accounting_company_code}
                onChange={(event) =>
                  setIntegrationForm((current) => ({
                    ...current,
                    accounting_company_code: event.target.value,
                  }))
                }
              />
            </label>
            <div className="settings-card mini-card">
              <p className="muted">
                API anahtarı: <strong>{integrationQuery.data?.accounting_api_key_set ? "Var" : "Yok"}</strong>
              </p>
              <p className="muted">
                Parola: <strong>{integrationQuery.data?.accounting_password_set ? "Var" : "Yok"}</strong>
              </p>
            </div>
          </div>
          <label>
            API anahtarı
            <input
              type="password"
              value={integrationForm.accounting_api_key}
              onChange={(event) =>
                setIntegrationForm((current) => ({
                  ...current,
                  accounting_api_key: event.target.value,
                  clear_accounting_api_key: false,
                }))
              }
            />
          </label>
          <label>
            Parola
            <input
              type="password"
              value={integrationForm.accounting_password}
              onChange={(event) =>
                setIntegrationForm((current) => ({
                  ...current,
                  accounting_password: event.target.value,
                  clear_accounting_password: false,
                }))
              }
            />
          </label>
          <div className="checkbox-row">
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={integrationForm.accounting_auto_export}
                onChange={(event) =>
                  setIntegrationForm((current) => ({
                    ...current,
                    accounting_auto_export: event.target.checked,
                  }))
                }
              />
              Onaylı belgeleri otomatik aktar
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={integrationForm.clear_accounting_api_key}
                onChange={(event) =>
                  setIntegrationForm((current) => ({
                    ...current,
                    clear_accounting_api_key: event.target.checked,
                    accounting_api_key: event.target.checked ? "" : current.accounting_api_key,
                  }))
                }
              />
              API anahtarını temizle
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={integrationForm.clear_accounting_password}
                onChange={(event) =>
                  setIntegrationForm((current) => ({
                    ...current,
                    clear_accounting_password: event.target.checked,
                    accounting_password: event.target.checked ? "" : current.accounting_password,
                  }))
                }
              />
              Parolayı temizle
            </label>
          </div>
          <div className="button-row">
            <button
              type="button"
              className="primary-button inline-button"
              disabled={isSavingIntegration}
              onClick={async () => {
                setError(null);
                setStatus(null);
                setIsSavingIntegration(true);
                try {
                  await updateIntegrationSettings({
                    accounting_provider: integrationForm.accounting_provider,
                    accounting_base_url: integrationForm.accounting_base_url,
                    accounting_username: integrationForm.accounting_username || null,
                    accounting_company_code: integrationForm.accounting_company_code || null,
                    accounting_auto_export: integrationForm.accounting_auto_export,
                    accounting_api_key: integrationForm.accounting_api_key || undefined,
                    clear_accounting_api_key: integrationForm.clear_accounting_api_key,
                    accounting_password: integrationForm.accounting_password || undefined,
                    clear_accounting_password: integrationForm.clear_accounting_password,
                  });
                  await integrationQuery.refetch();
                  setStatus("Entegrasyon ayarları kaydedildi.");
                  setIntegrationForm((current) => ({
                    ...current,
                    accounting_api_key: "",
                    accounting_password: "",
                    clear_accounting_api_key: false,
                    clear_accounting_password: false,
                  }));
                } catch (caught) {
                  setError(caught instanceof Error ? caught.message : "Entegrasyon ayarları kaydedilemedi.");
                } finally {
                  setIsSavingIntegration(false);
                }
              }}
            >
              {isSavingIntegration ? "Kaydediliyor..." : "Entegrasyon ayarlarını kaydet"}
            </button>
          </div>
        </div>
      </section>

      <section className="panel">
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
                value={mailForm.mail_provider}
                onChange={(event) =>
                  setMailForm((current) => ({
                    ...current,
                    mail_provider: event.target.value as "console" | "smtp",
                  }))
                }
              >
                <option value="console">Konsol</option>
                <option value="smtp">SMTP</option>
              </select>
            </label>
            <label>
              SMTP sunucusu
              <input
                value={mailForm.smtp_host}
                onChange={(event) => setMailForm((current) => ({ ...current, smtp_host: event.target.value }))}
              />
            </label>
            <label>
              SMTP port
              <input
                value={mailForm.smtp_port}
                onChange={(event) => setMailForm((current) => ({ ...current, smtp_port: event.target.value }))}
              />
            </label>
            <label>
              Kullanıcı adı
              <input
                value={mailForm.smtp_username}
                onChange={(event) =>
                  setMailForm((current) => ({ ...current, smtp_username: event.target.value }))
                }
              />
            </label>
            <label>
              Gönderen adresi
              <input
                value={mailForm.smtp_sender}
                onChange={(event) => setMailForm((current) => ({ ...current, smtp_sender: event.target.value }))}
              />
            </label>
            <div className="settings-card mini-card">
              <p className="muted">
                Aktif sağlayıcı: <strong>{postaSaglayicisiEtiketi(mailQuery.data?.mail_provider ?? "console")}</strong>
              </p>
              <p className="muted">
                Kayıtlı şifre: <strong>{mailQuery.data?.smtp_password_set ? "Var" : "Yok"}</strong>
              </p>
            </div>
          </div>
          <label>
            SMTP şifresi
            <input
              type="password"
              value={mailForm.smtp_password}
              onChange={(event) =>
                setMailForm((current) => ({
                  ...current,
                  smtp_password: event.target.value,
                  clear_smtp_password: false,
                }))
              }
            />
          </label>
          <div className="checkbox-row">
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={mailForm.clear_smtp_password}
                onChange={(event) =>
                  setMailForm((current) => ({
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
                checked={mailForm.smtp_use_tls}
                onChange={(event) => setMailForm((current) => ({ ...current, smtp_use_tls: event.target.checked }))}
              />
              STARTTLS kullan
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={mailForm.smtp_use_ssl}
                onChange={(event) => setMailForm((current) => ({ ...current, smtp_use_ssl: event.target.checked }))}
              />
              SSL kullan
            </label>
          </div>
          <label>
            Test alıcısı
            <input
              value={mailForm.test_recipient}
              onChange={(event) =>
                setMailForm((current) => ({ ...current, test_recipient: event.target.value }))
              }
            />
          </label>
          <div className="button-row">
            <button
              type="button"
              className="primary-button inline-button"
              disabled={isSavingMail}
              onClick={async () => {
                setError(null);
                setStatus(null);
                setIsSavingMail(true);
                try {
                  await updateMailSettings({
                    mail_provider: mailForm.mail_provider,
                    smtp_host: mailForm.smtp_host,
                    smtp_port: Number(mailForm.smtp_port),
                    smtp_username: mailForm.smtp_username || null,
                    smtp_password: mailForm.smtp_password || undefined,
                    clear_smtp_password: mailForm.clear_smtp_password,
                    smtp_sender: mailForm.smtp_sender,
                    smtp_use_tls: mailForm.smtp_use_tls,
                    smtp_use_ssl: mailForm.smtp_use_ssl,
                  });
                  await mailQuery.refetch();
                  setStatus("SMTP ayarları kaydedildi.");
                  setMailForm((current) => ({
                    ...current,
                    smtp_password: "",
                    clear_smtp_password: false,
                  }));
                } catch (caught) {
                  setError(caught instanceof Error ? caught.message : "SMTP ayarları kaydedilemedi.");
                } finally {
                  setIsSavingMail(false);
                }
              }}
            >
              {isSavingMail ? "Kaydediliyor..." : "SMTP ayarlarını kaydet"}
            </button>
            <button
              type="button"
              className="ghost-button inline-button"
              disabled={isSending}
              onClick={async () => {
                setError(null);
                setStatus(null);
                setIsSending(true);
                try {
                  const response = await sendTestEmailTo(mailForm.test_recipient);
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
        </div>
      </section>

      {status ? <p className="success-text">{status}</p> : null}
      {error ? <p className="error-text">{error}</p> : null}
    </div>
  );
}


import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";
import { login } from "../lib/api";

type FormValues = {
  email: string;
  password: string;
};

export function LoginPage() {
  const navigate = useNavigate();
  const { register, handleSubmit } = useForm<FormValues>({
    defaultValues: {
      email: "",
      password: "",
    },
  });
  const [error, setError] = useState<string | null>(null);

  const onSubmit = handleSubmit(async (values) => {
    setError(null);
    try {
      await login(values.email, values.password);
      navigate("/");
    } catch (loginError) {
      setError(loginError instanceof Error ? loginError.message : "Giriş başarısız. Lütfen tekrar deneyin.");
    }
  });

  return (
    <div className="login-page">
      <div className="login-shell">
        <section className="login-showcase">
          <div className="login-copy">
            <p className="eyebrow">Ön Muhasebe AI</p>
            <h1>Belgeden muhasebeye uzanan akışı tek panelde yönet.</h1>
            <p className="muted">
              Fiş, fatura ve irsaliyeleri yükle. Belge okuma ve veri çıkarma otomatik çalışsın,
              cari hesaplar ve dışa aktarım süreçleri aynı sistemde toplansın.
            </p>
          </div>

          <div className="login-highlights">
            <div className="login-highlight-card">
              <span className="detail-label">Canlı belge okuma</span>
              <strong>OpenAI destekli veri çıkarma</strong>
            </div>
            <div className="login-highlight-card">
              <span className="detail-label">Kontrol paneli</span>
              <strong>Gelir, gider, KDV ve inceleme takibi</strong>
            </div>
          </div>
        </section>

        <section className="login-card">
          <p className="eyebrow">Güvenli giriş</p>
          <h2>Oturum aç</h2>
          <form onSubmit={onSubmit} className="stack">
            <label>
              <span>E-posta</span>
              <input {...register("email")} type="email" autoComplete="email" />
            </label>
            <label>
              <span>Şifre</span>
              <input {...register("password")} type="password" autoComplete="current-password" />
            </label>
            {error ? <p className="error-text">{error}</p> : null}
            <button className="primary-button" type="submit">
              Kontrol paneline gir
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}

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
      email: "admin@example.com",
      password: "Admin123!",
    },
  });
  const [error, setError] = useState<string | null>(null);

  const onSubmit = handleSubmit(async (values) => {
    setError(null);
    try {
      await login(values.email, values.password);
      navigate("/");
    } catch (loginError) {
      setError(
        loginError instanceof Error
          ? loginError.message
          : "Giris basarisiz. Lutfen tekrar deneyin.",
      );
    }
  });

  return (
    <div className="login-page">
      <div className="login-card">
        <p className="eyebrow">Fiş. Fatura. İrsaliye.</p>
        <h1>On Muhasebe Yapay Zeka Sistemi</h1>
        <p className="muted">OCR, veri çıkarma, cari takibi ve elle inceleme tek akışta.</p>
        <form onSubmit={onSubmit} className="stack">
          <label>
            <span>E-posta</span>
            <input {...register("email")} type="email" />
          </label>
          <label>
            <span>Şifre</span>
            <input {...register("password")} type="password" />
          </label>
          {error ? <p className="error-text">{error}</p> : null}
          <button className="primary-button" type="submit">
            Oturum Aç
          </button>
        </form>
      </div>
    </div>
  );
}

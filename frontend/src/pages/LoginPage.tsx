/** Login page: OAuth2 password flow, redirects to the role landing route. */

import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { getApiErrorMessage } from "@/api/client";
import { useAuth } from "@/auth/context";
import { ROLE_HOME } from "@/auth/roles";

interface LocationState {
  from?: string;
  registeredEmail?: string;
}

export function LoginPage(): JSX.Element {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const state = (location.state as LocationState | null) ?? {};

  const [email, setEmail] = useState<string>(state.registeredEmail ?? "");
  const [password, setPassword] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user = await signIn(email.trim(), password);
      navigate(state.from ?? ROLE_HOME[user.role], { replace: true });
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось войти"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <section className="auth-hero">
        <div className="brand brand--light">
          <span className="brand-mark">МИ</span>
          <div>
            <div className="brand-name">MedInsurance</div>
            <div className="brand-sub">добровольное медицинское страхование</div>
          </div>
        </div>
        <h1>Оплата медицинских услуг по полису ДМС</h1>
        <p>
          Система ведёт полисы и застрахованных, принимает заявки, проводит проверку полиса и медицинскую
          экспертизу. Это не страхование жизни: оплачиваются медицинские услуги.
        </p>
        <ul className="auth-features">
          <li>Заявки на медицинские услуги и документы</li>
          <li>Проверка полиса, медицинская экспертиза и финансы</li>
          <li>Реестры оплаты клиникам с выгрузкой в Excel</li>
        </ul>
      </section>

      <section className="auth-card">
        <h2>Вход в систему</h2>
        <p className="muted">Введите email и пароль, выданные вашей организацией.</p>

        {state.registeredEmail ? (
          <div className="alert alert--success" role="status">
            Регистрация завершена. Войдите с email {state.registeredEmail}.
          </div>
        ) : null}

        {error ? (
          <div className="alert alert--error" role="alert">
            {error}
          </div>
        ) : null}

        <form onSubmit={handleSubmit} className="form">
          <label className="field">
            <span>Email</span>
            <input
              type="email"
              value={email}
              autoComplete="username"
              required
              onChange={(event) => setEmail(event.target.value)}
              placeholder="patient@medinsurance.ru"
            />
          </label>

          <label className="field">
            <span>Пароль</span>
            <input
              type="password"
              value={password}
              autoComplete="current-password"
              required
              minLength={8}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="••••••••"
            />
          </label>

          <button type="submit" className="button button--primary" disabled={submitting}>
            {submitting ? "Входим…" : "Войти"}
          </button>
        </form>

        <p className="auth-switch">
          Нет учётной записи? <Link to="/register">Зарегистрироваться как пациент</Link>
        </p>
      </section>
    </div>
  );
}

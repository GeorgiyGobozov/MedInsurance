/** Patient self-registration. Staff accounts are provisioned by the administrator. */

import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { register } from "@/api/auth";
import { getApiErrorMessage } from "@/api/client";

export function RegisterPage(): JSX.Element {
  const navigate = useNavigate();

  const [fullName, setFullName] = useState<string>("");
  const [email, setEmail] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [confirmation, setConfirmation] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);

    if (password !== confirmation) {
      setError("Пароли не совпадают");
      return;
    }

    setSubmitting(true);
    try {
      await register({ email: email.trim(), password, full_name: fullName.trim(), role: "patient" });
      navigate("/login", { replace: true, state: { registeredEmail: email.trim() } });
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось зарегистрироваться"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page auth-page--single">
      <section className="auth-card auth-card--wide">
        <h2>Регистрация пациента</h2>
        <p className="muted">
          Самостоятельно регистрируются только застрахованные лица. Учётные записи оператора, врача-эксперта,
          финансиста и администратора создаёт администратор системы.
        </p>

        {error ? (
          <div className="alert alert--error" role="alert">
            {error}
          </div>
        ) : null}

        <form onSubmit={handleSubmit} className="form">
          <label className="field">
            <span>ФИО</span>
            <input
              type="text"
              value={fullName}
              required
              minLength={2}
              maxLength={255}
              autoComplete="name"
              onChange={(event) => setFullName(event.target.value)}
              placeholder="Петров Пётр Петрович"
            />
          </label>

          <label className="field">
            <span>Email</span>
            <input
              type="email"
              value={email}
              required
              autoComplete="email"
              onChange={(event) => setEmail(event.target.value)}
              placeholder="patient@example.com"
            />
          </label>

          <div className="form-row">
            <label className="field">
              <span>Пароль</span>
              <input
                type="password"
                value={password}
                required
                minLength={8}
                autoComplete="new-password"
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Минимум 8 символов"
              />
            </label>

            <label className="field">
              <span>Повтор пароля</span>
              <input
                type="password"
                value={confirmation}
                required
                minLength={8}
                autoComplete="new-password"
                onChange={(event) => setConfirmation(event.target.value)}
                placeholder="Повторите пароль"
              />
            </label>
          </div>

          <p className="field-hint">
            Пароль должен содержать не менее 8 символов, хотя бы одну букву и одну цифру.
          </p>

          <label className="field">
            <span>Роль</span>
            <input type="text" value="Пациент" readOnly className="input--readonly" />
          </label>

          <button type="submit" className="button button--primary" disabled={submitting}>
            {submitting ? "Создаём…" : "Зарегистрироваться"}
          </button>
        </form>

        <p className="auth-switch">
          Уже есть аккаунт? <Link to="/login">Войти</Link>
        </p>
      </section>
    </div>
  );
}

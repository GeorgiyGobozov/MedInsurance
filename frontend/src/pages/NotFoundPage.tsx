/** 404 page. */

import { Link } from "react-router-dom";

export function NotFoundPage(): JSX.Element {
  return (
    <div className="auth-page auth-page--single">
      <section className="auth-card">
        <p className="eyebrow">Ошибка 404</p>
        <h1>Страница не найдена</h1>
        <p className="muted">
          Такой раздел не существует или был перемещён. Вернитесь на рабочий стол и продолжите
          работу.
        </p>
        <Link className="button button--primary" to="/dashboard">
          На рабочий стол
        </Link>
      </section>
    </div>
  );
}

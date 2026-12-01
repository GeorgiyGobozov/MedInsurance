/** Account management for the administrator: create staff and toggle access. */

import { useCallback, useEffect, useState, type FormEvent } from "react";

import { createUser, fetchUsers, setUserActive } from "@/api/auth";
import { isRequestCanceled } from "@/api/cancel";
import { getApiErrorMessage } from "@/api/client";
import { formatDate, ROLE_LABELS } from "@/auth/roles";
import { EmptyState } from "@/shared/EmptyState";
import { Modal } from "@/shared/Modal";
import { useDebouncedValue } from "@/shared/useDebouncedValue";
import type { Page, Role, User } from "@/types";

const ROLES: Role[] = ["patient", "operator", "doctor", "financier", "admin"];

interface UserFormProps {
  onClose: () => void;
  onCreated: () => void;
}

function UserForm({ onClose, onCreated }: UserFormProps): JSX.Element {
  const [fullName, setFullName] = useState<string>("");
  const [email, setEmail] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [role, setRole] = useState<Role>("operator");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await createUser({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        role,
      });
      onCreated();
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось создать пользователя"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal title="Новый пользователь" onClose={onClose}>
      {error ? <div className="alert alert--error">{error}</div> : null}
      <form className="form" onSubmit={handleSubmit}>
        <label className="field">
          <span>ФИО</span>
          <input
            type="text"
            value={fullName}
            required
            minLength={2}
            maxLength={255}
            onChange={(event) => setFullName(event.target.value)}
          />
        </label>
        <label className="field">
          <span>Email</span>
          <input
            type="email"
            value={email}
            required
            onChange={(event) => setEmail(event.target.value)}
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
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          <label className="field">
            <span>Роль</span>
            <select value={role} onChange={(event) => setRole(event.target.value as Role)}>
              {ROLES.map((option) => (
                <option key={option} value={option}>
                  {ROLE_LABELS[option]}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="form-actions">
          <button type="submit" className="button button--primary" disabled={submitting}>
            {submitting ? "Создаём…" : "Создать"}
          </button>
          <button type="button" className="button" onClick={onClose}>
            Отмена
          </button>
        </div>
      </form>
    </Modal>
  );
}

export function UsersPage(): JSX.Element {
  const [data, setData] = useState<Page<User> | null>(null);
  const [page, setPage] = useState<number>(1);
  const [searchInput, setSearchInput] = useState<string>("");
  const [role, setRole] = useState<Role | "">("");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState<number>(0);
  const [formOpen, setFormOpen] = useState<boolean>(false);
  const debouncedSearch = useDebouncedValue(searchInput, 300);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, role]);

  const load = useCallback(
    async (signal: AbortSignal): Promise<void> => {
      setLoading(true);
      setError(null);
      try {
        setData(
          await fetchUsers(
            {
              page,
              size: 15,
              role: role === "" ? undefined : role,
              search: debouncedSearch.trim() === "" ? undefined : debouncedSearch.trim(),
            },
            signal,
          ),
        );
      } catch (caught) {
        if (isRequestCanceled(caught) || signal.aborted) {
          return;
        }
        setError(getApiErrorMessage(caught, "Не удалось загрузить пользователей"));
      } finally {
        if (!signal.aborted) {
          setLoading(false);
        }
      }
    },
    [debouncedSearch, page, role],
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load, reloadKey]);

  const toggle = async (user: User): Promise<void> => {
    try {
      await setUserActive(user.id, !user.is_active);
      setReloadKey((current) => current + 1);
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось изменить доступ"));
    }
  };

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Пользователи</h1>
          <p className="muted">Учётные записи пациентов и сотрудников, роли и доступ.</p>
        </div>
        <button type="button" className="button button--primary" onClick={() => setFormOpen(true)}>
          Новый пользователь
        </button>
      </header>

      <div className="toolbar">
        <div className="search-input">
          <input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Поиск по ФИО или email"
            aria-label="Поиск пользователей"
          />
        </div>
        <label className="field field--inline">
          <span>Роль</span>
          <select
            value={role}
            onChange={(event) => setRole(event.target.value as Role | "")}
          >
            <option value="">Все роли</option>
            {ROLES.map((option) => (
              <option key={option} value={option}>
                {ROLE_LABELS[option]}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error ? <div className="alert alert--error">{error}</div> : null}

      {loading ? (
        <div className="page-loader">Загружаем пользователей…</div>
      ) : data && data.items.length > 0 ? (
        <>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>ФИО</th>
                  <th>Email</th>
                  <th>Роль</th>
                  <th>Создан</th>
                  <th>Доступ</th>
                  <th aria-label="Действия" />
                </tr>
              </thead>
              <tbody>
                {data.items.map((user) => (
                  <tr key={user.id}>
                    <td>{user.full_name}</td>
                    <td>{user.email}</td>
                    <td>{ROLE_LABELS[user.role]}</td>
                    <td>{formatDate(user.created_at)}</td>
                    <td>
                      <span className={user.is_active ? "chip chip--success" : "chip"}>
                        {user.is_active ? "Активен" : "Отключён"}
                      </span>
                    </td>
                    <td className="cell-actions">
                      <button
                        type="button"
                        className="button button--ghost"
                        onClick={() => void toggle(user)}
                      >
                        {user.is_active ? "Отключить" : "Включить"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="pagination">
            <span className="muted">
              Всего {data.total} · страница {data.page} из {Math.max(1, data.pages)}
            </span>
            <div className="pagination-actions">
              <button
                type="button"
                className="button"
                disabled={page <= 1}
                onClick={() => setPage((current) => Math.max(1, current - 1))}
              >
                Назад
              </button>
              <button
                type="button"
                className="button"
                disabled={page >= data.pages}
                onClick={() => setPage((current) => current + 1)}
              >
                Вперёд
              </button>
            </div>
          </div>
        </>
      ) : (
        <EmptyState title="Пользователи не найдены" description="Измените условия поиска." />
      )}

      {formOpen ? (
        <UserForm
          onClose={() => setFormOpen(false)}
          onCreated={() => {
            setFormOpen(false);
            setReloadKey((current) => current + 1);
          }}
        />
      ) : null}
    </div>
  );
}

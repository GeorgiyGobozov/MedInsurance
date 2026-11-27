/** Claims register: patient list or role queue with search, filters and pagination. */

import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { fetchClaims, fetchMyClaims } from "@/api/claims";
import { isRequestCanceled } from "@/api/cancel";
import { getApiErrorMessage } from "@/api/client";
import { useAuth } from "@/auth/context";
import { CLAIM_STATUS_LABELS, formatDateTime, formatMoney } from "@/auth/roles";
import { EmptyState } from "@/shared/EmptyState";
import { Icon } from "@/shared/Icon";
import { StatusBadge } from "@/shared/StatusBadge";
import { useDebouncedValue } from "@/shared/useDebouncedValue";
import type { Claim, ClaimStatus, Page } from "@/types";

const STATUS_OPTIONS: ClaimStatus[] = [
  "DRAFT",
  "SUBMITTED",
  "POLICY_CHECK_OK",
  "MEDICAL_REVIEW",
  "APPROVED",
  "REJECTED",
  "FINANCE_REVIEW",
  "FINANCE_APPROVED",
  "PAID",
];

type Scope = "operator" | "doctor" | "finance" | "all";

const SCOPE_LABELS: Record<Scope, string> = {
  operator: "Проверка полиса",
  doctor: "Медицинская экспертиза",
  finance: "Финансы",
  all: "Все заявки",
};

const DEFAULT_SCOPE: Record<string, Scope> = {
  operator: "operator",
  doctor: "doctor",
  financier: "finance",
  admin: "all",
};

export function ClaimsPage(): JSX.Element {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const isPatient = user?.role === "patient";

  const initialScope = (searchParams.get("scope") as Scope | null) ?? DEFAULT_SCOPE[user?.role ?? "admin"] ?? "all";
  const [scope, setScope] = useState<Scope>(initialScope);
  const [data, setData] = useState<Page<Claim> | null>(null);
  const [page, setPage] = useState<number>(1);
  const [searchInput, setSearchInput] = useState<string>("");
  const [status, setStatus] = useState<ClaimStatus | "">("");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const debouncedSearch = useDebouncedValue(searchInput, 300);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, scope, status]);

  const load = useCallback(
    async (signal: AbortSignal): Promise<void> => {
      if (!user) {
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const search = debouncedSearch.trim() === "" ? undefined : debouncedSearch.trim();
        const filters = {
          page,
          size: 12,
          status: status === "" ? undefined : status,
          search,
        };
        if (isPatient) {
          setData(await fetchMyClaims(filters, signal));
        } else {
          setData(
            await fetchClaims(
              {
                ...filters,
                scope: scope === "all" ? undefined : scope,
              },
              signal,
            ),
          );
        }
      } catch (caught) {
        if (isRequestCanceled(caught) || signal.aborted) {
          return;
        }
        setError(getApiErrorMessage(caught, "Не удалось загрузить заявки"));
      } finally {
        if (!signal.aborted) {
          setLoading(false);
        }
      }
    },
    [debouncedSearch, isPatient, page, scope, status, user],
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const changeScope = (next: Scope): void => {
    setScope(next);
    if (next === "all") {
      searchParams.delete("scope");
    } else {
      searchParams.set("scope", next);
    }
    setSearchParams(searchParams, { replace: true });
  };

  if (!user) {
    return <div className="page-loader">Загружаем профиль…</div>;
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>{isPatient ? "Мои заявки" : "Реестр заявок"}</h1>
          <p className="muted">
            {isPatient
              ? "Черновики можно редактировать, отправленные заявки доступны для отслеживания."
              : "Очереди по этапам обработки. Откройте заявку, чтобы выполнить действие по своей роли."}
          </p>
        </div>
        {isPatient ? (
          <Link className="button button--primary" to="/claims/new">
            <Icon name="plus" size={17} />
            Новая заявка
          </Link>
        ) : null}
      </header>

      {!isPatient ? (
        <div className="segmented" role="tablist" aria-label="Очередь заявок">
          {(Object.keys(SCOPE_LABELS) as Scope[]).map((item) => (
            <button
              key={item}
              type="button"
              role="tab"
              aria-selected={scope === item}
              className={scope === item ? "segmented-item segmented-item--active" : "segmented-item"}
              onClick={() => changeScope(item)}
            >
              {SCOPE_LABELS[item]}
            </button>
          ))}
        </div>
      ) : null}

      <div className="toolbar toolbar--spread">
        <div className="search-input">
          <Icon name="search" size={17} />
          <input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder={isPatient ? "Поиск по номеру заявки" : "Номер заявки, пациент или полис"}
            aria-label="Поиск заявок"
          />
        </div>

        <label className="field field--inline">
          <span>Статус</span>
          <select
            value={status}
            onChange={(event) => setStatus(event.target.value as ClaimStatus | "")}
          >
            <option value="">Все статусы</option>
            {STATUS_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {CLAIM_STATUS_LABELS[option]}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error ? (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="page-loader" role="status">
          Загружаем заявки…
        </div>
      ) : data && data.items.length > 0 ? (
        <>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Номер</th>
                  <th>Статус</th>
                  {!isPatient ? <th>Пациент</th> : null}
                  <th>Полис</th>
                  <th>Услуга</th>
                  <th>Сумма</th>
                  <th>Создана</th>
                  <th aria-label="Действия" />
                </tr>
              </thead>
              <tbody>
                {data.items.map((claim) => (
                  <tr key={claim.id}>
                    <td className="mono">
                      <Link to={`/claims/${claim.id}`}>{claim.number}</Link>
                    </td>
                    <td>
                      <StatusBadge status={claim.status} />
                    </td>
                    {!isPatient ? <td>{claim.author?.full_name ?? `ID ${claim.author_id}`}</td> : null}
                    <td className="mono">{claim.policy?.number ?? "—"}</td>
                    <td className="cell-ellipsis" title={claim.service_description ?? ""}>
                      {claim.service_description ?? "—"}
                    </td>
                    <td>{formatMoney(claim.requested_amount)}</td>
                    <td>{formatDateTime(claim.created_at)}</td>
                    <td className="cell-actions">
                      <Link className="button button--ghost" to={`/claims/${claim.id}`}>
                        Открыть
                      </Link>
                      {isPatient && claim.status === "DRAFT" ? (
                        <Link className="button button--ghost" to={`/claims/${claim.id}/edit`}>
                          Изменить
                        </Link>
                      ) : null}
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
                Вперед
              </button>
            </div>
          </div>
        </>
      ) : (
        <EmptyState
          title={isPatient ? "Заявок пока нет" : "В очереди нет заявок"}
          description={
            isPatient
              ? "Создайте заявку, укажите услугу и приложите документы."
              : "Измените фильтры или выберите другой этап обработки."
          }
        >
          {isPatient ? (
            <Link className="button button--primary" to="/claims/new">
              Создать заявку
            </Link>
          ) : null}
        </EmptyState>
      )}
    </div>
  );
}

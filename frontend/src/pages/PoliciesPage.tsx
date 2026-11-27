/** Policy catalogue: admin CRUD, operator read-only view (US 1.5). */

import { useCallback, useEffect, useState, type FormEvent } from "react";

import { fetchUsers } from "@/api/auth";
import { isRequestCanceled } from "@/api/cancel";
import { createPolicy, deletePolicy, fetchPolicies, updatePolicy } from "@/api/policies";
import { getApiErrorMessage } from "@/api/client";
import { useAuth } from "@/auth/context";
import { formatDate, formatMoney, POLICY_STATUS_LABELS } from "@/auth/roles";
import { EmptyState } from "@/shared/EmptyState";
import { Modal } from "@/shared/Modal";
import { StatusBadge } from "@/shared/StatusBadge";
import { useDebouncedValue } from "@/shared/useDebouncedValue";
import type { Page, Policy, PolicyPayload, PolicyStatus, User } from "@/types";

const STATUS_OPTIONS: PolicyStatus[] = ["ACTIVE", "EXPIRED", "BLOCKED"];

interface PolicyFormProps {
  initial: Policy | null;
  onClose: () => void;
  onSaved: () => void;
}

const todayIso = (): string => new Date().toISOString().slice(0, 10);
const plusYearIso = (): string => {
  const next = new Date();
  next.setFullYear(next.getFullYear() + 1);
  return next.toISOString().slice(0, 10);
};

function PolicyForm({ initial, onClose, onSaved }: PolicyFormProps): JSX.Element {
  const [number, setNumber] = useState<string>(initial?.number ?? "");
  const [programName, setProgramName] = useState<string>(initial?.program_name ?? "ДМС «Стандарт»");
  const [insuranceCompany, setInsuranceCompany] = useState<string>(
    initial?.insurance_company ?? "MedInsurance",
  );
  const [validFrom, setValidFrom] = useState<string>(initial?.valid_from ?? todayIso());
  const [validTo, setValidTo] = useState<string>(initial?.valid_to ?? plusYearIso());
  const [coverageLimit, setCoverageLimit] = useState<string>(initial?.coverage_limit ?? "500000.00");
  const [status, setStatus] = useState<PolicyStatus>(initial?.status ?? "ACTIVE");
  const [comment, setComment] = useState<string>(initial?.comment ?? "");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);

  // Асинхронный выбор пациента: поиск по справочнику через GET /auth/users.
  const [patientId, setPatientId] = useState<string>(initial ? String(initial.patient_id) : "");
  const [patientQuery, setPatientQuery] = useState<string>(initial?.patient?.full_name ?? "");
  const [patientOptions, setPatientOptions] = useState<User[]>([]);
  const [patientSearching, setPatientSearching] = useState<boolean>(false);
  const [patientListOpen, setPatientListOpen] = useState<boolean>(false);
  const debouncedPatientQuery = useDebouncedValue(patientQuery, 300);

  useEffect(() => {
    const controller = new AbortController();
    const search = async (): Promise<void> => {
      setPatientSearching(true);
      try {
        const page = await fetchUsers(
          {
            role: "patient",
            size: 50,
            search: debouncedPatientQuery.trim() === "" ? undefined : debouncedPatientQuery.trim(),
          },
          controller.signal,
        );
        setPatientOptions(page.items);
      } catch (caught) {
        if (!isRequestCanceled(caught) && !controller.signal.aborted) {
          setPatientOptions([]);
        }
      } finally {
        if (!controller.signal.aborted) {
          setPatientSearching(false);
        }
      }
    };
    void search();
    return () => controller.abort();
  }, [debouncedPatientQuery]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);

    if (patientId === "") {
      setError("Выберите пациента: полис привязывается к застрахованному лицу");
      return;
    }
    if (validTo < validFrom) {
      setError("Дата окончания не может быть раньше даты начала");
      return;
    }

    const payload: PolicyPayload = {
      number: number.trim(),
      patient_id: Number(patientId),
      program_name: programName.trim(),
      insurance_company: insuranceCompany.trim(),
      valid_from: validFrom,
      valid_to: validTo,
      coverage_limit: coverageLimit,
      status,
      comment: comment.trim() === "" ? null : comment.trim(),
    };

    setSubmitting(true);
    try {
      if (initial) {
        await updatePolicy(initial.id, payload);
      } else {
        await createPolicy(payload);
      }
      onSaved();
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось сохранить полис"));
    } finally {
      setSubmitting(false);
    }
  };

  const selectedPatient = patientOptions.find((patient) => String(patient.id) === patientId);

  return (
    <Modal title={initial ? `Полис ${initial.number}` : "Новый полис"} onClose={onClose}>
      {error ? (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      ) : null}

      <form className="form" onSubmit={handleSubmit}>
        <div className="form-row">
          <label className="field">
            <span>Номер полиса</span>
            <input
              type="text"
              value={number}
              required
              minLength={3}
              maxLength={32}
              onChange={(event) => setNumber(event.target.value)}
              placeholder="POL-2026-000123"
            />
          </label>

          <label className="field">
            <span>Пациент</span>
            <input
              type="search"
              value={patientQuery}
              autoComplete="off"
              onChange={(event) => {
                setPatientQuery(event.target.value);
                setPatientId("");
                setPatientListOpen(true);
              }}
              onFocus={() => setPatientListOpen(true)}
              placeholder="Начните вводить ФИО или email"
              aria-label="Поиск пациента"
            />
            <span className="field-hint">
              {patientSearching
                ? "Ищем пациентов…"
                : selectedPatient
                  ? `Выбран: ${selectedPatient.full_name} (ID ${selectedPatient.id})`
                  : patientId !== ""
                    ? `Выбран пациент с ID ${patientId}`
                    : "Выберите пациента из результатов поиска"}
            </span>
          </label>
        </div>

        {patientListOpen ? (
          <ul className="picker-list" role="listbox" aria-label="Пациенты">
            {patientOptions.length === 0 ? (
              <li className="picker-empty">{patientSearching ? "Ищем…" : "Пациенты не найдены"}</li>
            ) : (
              patientOptions.map((patient) => (
                <li key={patient.id}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={String(patient.id) === patientId}
                    className={
                      String(patient.id) === patientId
                        ? "picker-option picker-option--selected"
                        : "picker-option"
                    }
                    onClick={() => {
                      setPatientId(String(patient.id));
                      setPatientQuery(`${patient.full_name} (${patient.email})`);
                      setPatientListOpen(false);
                    }}
                  >
                    <strong>{patient.full_name}</strong>
                    <span className="muted">{patient.email}</span>
                  </button>
                </li>
              ))
            )}
          </ul>
        ) : null}

        <div className="form-row">
          <label className="field">
            <span>Программа ДМС</span>
            <input
              type="text"
              value={programName}
              required
              maxLength={150}
              onChange={(event) => setProgramName(event.target.value)}
            />
          </label>

          <label className="field">
            <span>Страховая компания</span>
            <input
              type="text"
              value={insuranceCompany}
              maxLength={150}
              onChange={(event) => setInsuranceCompany(event.target.value)}
            />
          </label>
        </div>

        <div className="form-row">
          <label className="field">
            <span>Действует с</span>
            <input
              type="date"
              value={validFrom}
              required
              onChange={(event) => setValidFrom(event.target.value)}
            />
          </label>

          <label className="field">
            <span>Действует по</span>
            <input
              type="date"
              value={validTo}
              required
              onChange={(event) => setValidTo(event.target.value)}
            />
          </label>
        </div>

        <div className="form-row">
          <label className="field">
            <span>Лимит покрытия, ₽</span>
            <input
              type="number"
              min="0"
              step="0.01"
              value={coverageLimit}
              required
              onChange={(event) => setCoverageLimit(event.target.value)}
            />
          </label>

          <label className="field">
            <span>Статус</span>
            <select value={status} onChange={(event) => setStatus(event.target.value as PolicyStatus)}>
              {STATUS_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {POLICY_STATUS_LABELS[option]}
                </option>
              ))}
            </select>
          </label>
        </div>

        <label className="field">
          <span>Комментарий</span>
          <textarea
            value={comment}
            rows={2}
            maxLength={2000}
            onChange={(event) => setComment(event.target.value)}
          />
        </label>

        <div className="form-actions">
          <button type="submit" className="button button--primary" disabled={submitting}>
            {submitting ? "Сохраняем…" : "Сохранить"}
          </button>
          <button type="button" className="button" onClick={onClose}>
            Отмена
          </button>
        </div>
      </form>
    </Modal>
  );
}

export function PoliciesPage(): JSX.Element {
  const { user } = useAuth();
  const isAdmin = user?.role === "admin";

  const [data, setData] = useState<Page<Policy> | null>(null);
  const [page, setPage] = useState<number>(1);
  const [searchInput, setSearchInput] = useState<string>("");
  const [search, setSearch] = useState<string>("");
  const [status, setStatus] = useState<PolicyStatus | "">("");
  const [includeDeleted, setIncludeDeleted] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState<number>(0);

  const [formState, setFormState] = useState<{ open: boolean; policy: Policy | null }>({
    open: false,
    policy: null,
  });

  const debouncedSearch = useDebouncedValue(searchInput, 300);

  // Поиск с задержкой: каждое новое значение начинает список с первой страницы.
  useEffect(() => {
    setSearch(debouncedSearch.trim());
    setPage(1);
  }, [debouncedSearch]);

  const load = useCallback(
    async (signal: AbortSignal): Promise<void> => {
      setLoading(true);
      setError(null);
      try {
        const response = await fetchPolicies(
          {
            page,
            size: 10,
            search: search === "" ? undefined : search,
            status: status === "" ? undefined : status,
            include_deleted: includeDeleted,
          },
          signal,
        );
        setData(response);
      } catch (caught) {
        if (isRequestCanceled(caught) || signal.aborted) {
          return;
        }
        setError(getApiErrorMessage(caught, "Не удалось загрузить полисы"));
      } finally {
        if (!signal.aborted) {
          setLoading(false);
        }
      }
    },
    [page, search, status, includeDeleted],
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load, reloadKey]);

  const openCreate = (): void => setFormState({ open: true, policy: null });
  const openEdit = (policy: Policy): void => setFormState({ open: true, policy });
  const closeForm = (): void => setFormState({ open: false, policy: null });

  const handleSaved = (): void => {
    closeForm();
    setReloadKey((current) => current + 1);
  };

  const handleDelete = async (policy: Policy): Promise<void> => {
    const confirmed = window.confirm(
      `Удалить полис ${policy.number}? Запись будет помечена как удалённая (soft delete).`,
    );
    if (!confirmed) {
      return;
    }
    try {
      await deletePolicy(policy.id);
      setReloadKey((current) => current + 1);
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось удалить полис"));
    }
  };

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Справочник полисов</h1>
          <p className="muted">
            {isAdmin
              ? "Администратор управляет полисами; удаление — мягкое, с сохранением истории."
              : "Режим чтения: управление полисами доступно администратору."}
          </p>
        </div>
        {isAdmin ? (
          <button type="button" className="button button--primary" onClick={openCreate}>
            Новый полис
          </button>
        ) : null}
      </header>

      <div className="toolbar">
        <div className="toolbar-form">
          <input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Поиск по номеру, программе или ФИО"
            aria-label="Поиск полисов"
          />
        </div>

        <label className="field field--inline">
          <span>Статус</span>
          <select
            value={status}
            onChange={(event) => {
              setStatus(event.target.value as PolicyStatus | "");
              setPage(1);
            }}
          >
            <option value="">Все</option>
            {STATUS_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {POLICY_STATUS_LABELS[option]}
              </option>
            ))}
          </select>
        </label>

        {isAdmin ? (
          <label className="checkbox">
            <input
              type="checkbox"
              checked={includeDeleted}
              onChange={(event) => {
                setIncludeDeleted(event.target.checked);
                setPage(1);
              }}
            />
            <span>Показать удалённые</span>
          </label>
        ) : null}
      </div>

      {error ? (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="page-loader" role="status">
          Загружаем полисы…
        </div>
      ) : data && data.items.length > 0 ? (
        <>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Номер</th>
                  <th>Пациент</th>
                  <th>Программа</th>
                  <th>Период</th>
                  <th>Лимит</th>
                  <th>Остаток</th>
                  <th>Статус</th>
                  {isAdmin ? <th aria-label="Действия" /> : null}
                </tr>
              </thead>
              <tbody>
                {data.items.map((policy) => (
                  <tr key={policy.id}>
                    <td className="mono">{policy.number}</td>
                    <td>{policy.patient?.full_name ?? `ID ${policy.patient_id}`}</td>
                    <td>{policy.program_name}</td>
                    <td>
                      {formatDate(policy.valid_from)} — {formatDate(policy.valid_to)}
                    </td>
                    <td>{formatMoney(policy.coverage_limit)}</td>
                    <td>{formatMoney(policy.remaining_limit)}</td>
                    <td>
                      <StatusBadge status={policy.status} />
                    </td>
                    {isAdmin ? (
                      <td className="cell-actions">
                        <button
                          type="button"
                          className="button button--ghost"
                          onClick={() => openEdit(policy)}
                        >
                          Изменить
                        </button>
                        <button
                          type="button"
                          className="button button--danger-ghost"
                          onClick={() => void handleDelete(policy)}
                        >
                          Удалить
                        </button>
                      </td>
                    ) : null}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="pagination">
            <button
              type="button"
              className="button"
              disabled={page <= 1}
              onClick={() => setPage((current) => Math.max(1, current - 1))}
            >
              Назад
            </button>
            <span className="muted">
              Всего {data.total} · страница {data.page} из {Math.max(1, data.pages)}
            </span>
            <button
              type="button"
              className="button"
              disabled={page >= data.pages}
              onClick={() => setPage((current) => current + 1)}
            >
              Вперед
            </button>
          </div>
        </>
      ) : (
        <EmptyState
          title="Полисов не найдено"
          description="Измените условия поиска или создайте новый полис."
        />
      )}

      {formState.open ? (
        <PolicyForm initial={formState.policy} onClose={closeForm} onSaved={handleSaved} />
      ) : null}
    </div>
  );
}

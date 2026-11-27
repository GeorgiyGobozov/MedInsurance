/** Create or edit a claim draft with an optional medical organization. */

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { isRequestCanceled } from "@/api/cancel";
import { createClaim, fetchClaim, submitClaim, updateClaim } from "@/api/claims";
import { getApiErrorMessage } from "@/api/client";
import { fetchOrganizations } from "@/api/organizations";
import { fetchMyPolicies } from "@/api/policies";
import { formatDate, formatMoney, POLICY_STATUS_LABELS } from "@/auth/roles";
import { Icon } from "@/shared/Icon";
import type { ClaimPayload, MedicalOrganization, Policy } from "@/types";

import {
  EMPTY_CLAIM_FORM,
  validateClaimForm,
  type ClaimFormErrors,
  type ClaimFormValues,
} from "./claimFormValidation";

export function ClaimFormPage(): JSX.Element {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const isEdit = Boolean(id);

  const [form, setForm] = useState<ClaimFormValues>(EMPTY_CLAIM_FORM);
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [organizations, setOrganizations] = useState<MedicalOrganization[]>([]);
  const [organizationId, setOrganizationId] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<ClaimFormErrors>({});
  const [sendNow, setSendNow] = useState<boolean>(false);

  const load = useCallback(
    async (signal: AbortSignal): Promise<void> => {
      setLoading(true);
      setError(null);
      try {
        const [policyPage, organizationList] = await Promise.all([
          fetchMyPolicies(signal),
          fetchOrganizations(signal),
        ]);
        setPolicies(policyPage.items);
        setOrganizations(organizationList);

        if (id) {
          const claim = await fetchClaim(Number(id), signal);
          if (claim.status !== "DRAFT") {
            setError("Заявка уже отправлена — редактирование недоступно.");
          } else {
            setForm({
              policyId: claim.policy_id ? String(claim.policy_id) : "",
              service: claim.service_description ?? "",
              diagnosis: claim.diagnosis ?? "",
              amount: claim.requested_amount ?? "",
              comment: claim.comment ?? "",
            });
            setOrganizationId(
              claim.medical_organization_id ? String(claim.medical_organization_id) : "",
            );
          }
        } else {
          const active = policyPage.items.find((policy) => policy.status === "ACTIVE");
          setForm({ ...EMPTY_CLAIM_FORM, policyId: active ? String(active.id) : "" });
        }
      } catch (caught) {
        if (isRequestCanceled(caught) || signal.aborted) {
          return;
        }
        setError(getApiErrorMessage(caught, "Не удалось загрузить данные формы"));
      } finally {
        if (!signal.aborted) {
          setLoading(false);
        }
      }
    },
    [id],
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const update = (field: keyof ClaimFormValues, value: string): void => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const validate = (): boolean => {
    const errors = validateClaimForm(form);
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const persist = async (sendNow: boolean): Promise<void> => {
    const payload: ClaimPayload = {
      policy_id: form.policyId === "" ? null : Number(form.policyId),
      medical_organization_id: organizationId === "" ? null : Number(organizationId),
      service_description: form.service.trim() === "" ? null : form.service.trim(),
      diagnosis: form.diagnosis.trim() === "" ? null : form.diagnosis.trim(),
      requested_amount: form.amount === "" ? null : form.amount,
      comment: form.comment.trim() === "" ? null : form.comment.trim(),
    };

    const saved = id ? await updateClaim(Number(id), payload) : await createClaim(payload);
    if (sendNow) {
      await submitClaim(saved.id);
    }
    navigate(`/claims/${saved.id}`, { replace: true });
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);
    if (!validate()) {
      return;
    }
    if (sendNow && form.policyId === "") {
      setError("Перед отправкой выберите полис");
      return;
    }

    setSubmitting(true);
    try {
      await persist(sendNow);
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось сохранить заявку"));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="page-loader">Загружаем форму…</div>;
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>{isEdit ? "Редактирование заявки" : "Новая заявка"}</h1>
          <p className="muted">
            Опишите медицинскую услугу и приложите документы. После отправки заявка уходит
            оператору на проверку полиса.
          </p>
        </div>
        <Link className="button" to="/claims">
          К списку заявок
        </Link>
      </header>

      {error ? (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      ) : null}

      <form className="card form" onSubmit={(event) => void handleSubmit(event)}>
        <label className="field">
          <span>Полис</span>
          <select value={form.policyId} onChange={(event) => update("policyId", event.target.value)}>
            <option value="">Без полиса</option>
            {policies.map((policy) => (
              <option key={policy.id} value={policy.id}>
                {policy.number} · {policy.program_name} · {POLICY_STATUS_LABELS[policy.status]} · до{" "}
                {formatDate(policy.valid_to)} (остаток {formatMoney(policy.remaining_limit)})
              </option>
            ))}
          </select>
          <span className="field-hint">
            Показаны только ваши полисы. Если полиса нет в списке, обратитесь в страховую.
          </span>
        </label>

        <label className="field">
          <span>Медицинская организация</span>
          <select
            value={organizationId}
            onChange={(event) => setOrganizationId(event.target.value)}
          >
            <option value="">Выберите клинику</option>
            {organizations.map((organization) => (
              <option key={organization.id} value={organization.id}>
                {organization.name}
                {organization.address ? ` · ${organization.address}` : ""}
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Медицинская услуга *</span>
          <textarea
            value={form.service}
            rows={3}
            maxLength={4000}
            onChange={(event) => update("service", event.target.value)}
            placeholder="Например: консультация кардиолога, ЭКГ"
          />
          {fieldErrors.service ? <span className="field-error">{fieldErrors.service}</span> : null}
        </label>

        <div className="form-row">
          <label className="field">
            <span>Диагноз (МКБ-10)</span>
            <input
              type="text"
              value={form.diagnosis}
              maxLength={500}
              onChange={(event) => update("diagnosis", event.target.value)}
              placeholder="I10"
            />
          </label>

          <label className="field">
            <span>Ожидаемая сумма, ₽</span>
            <input
              type="number"
              min="0"
              step="0.01"
              value={form.amount}
              onChange={(event) => update("amount", event.target.value)}
              placeholder="4500.00"
            />
            {fieldErrors.amount ? <span className="field-error">{fieldErrors.amount}</span> : null}
          </label>
        </div>

        <label className="field">
          <span>Комментарий</span>
          <textarea
            value={form.comment}
            rows={2}
            maxLength={4000}
            onChange={(event) => update("comment", event.target.value)}
            placeholder="Дополнительные сведения для страховой"
          />
        </label>

        <div className="form-actions">
          <button
            type="submit"
            className="button"
            disabled={submitting}
            onClick={() => setSendNow(false)}
          >
            {submitting && !sendNow ? "Сохраняем…" : isEdit ? "Сохранить изменения" : "Сохранить черновик"}
          </button>
          <button
            type="submit"
            className="button button--primary"
            disabled={submitting}
            onClick={() => setSendNow(true)}
          >
            <Icon name="upload" size={16} />
            {submitting && sendNow ? "Отправляем…" : "Сохранить и отправить"}
          </button>
          <Link className="button button--ghost" to="/claims">
            Отмена
          </Link>
        </div>
      </form>
    </div>
  );
}

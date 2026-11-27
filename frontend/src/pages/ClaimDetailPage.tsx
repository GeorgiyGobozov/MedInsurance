/** Claim card: full workflow actions, documents, audit trail and comments. */

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import { Link, useParams } from "react-router-dom";

import { isRequestCanceled } from "@/api/cancel";
import {
  addComment,
  deleteClaimFile,
  downloadClaimFile,
  fetchClaim,
  financeDecision,
  medicalDecision,
  policyCheck,
  startFinanceReview,
  startMedicalReview,
  submitClaim,
  uploadClaimFile,
} from "@/api/claims";
import { getApiErrorMessage } from "@/api/client";
import { useAuth } from "@/auth/context";
import {
  CLAIM_STATUS_LABELS,
  formatDate,
  formatDateTime,
  formatFileSize,
  formatMoney,
  HISTORY_ACTION_LABELS,
  PAYMENT_TYPE_LABELS,
} from "@/auth/roles";
import { Icon } from "@/shared/Icon";
import { SectionCard } from "@/shared/StatCard";
import { StatusBadge } from "@/shared/StatusBadge";
import type { ClaimDetail, PaymentType } from "@/types";

type BusyAction = "submit" | "policy" | "medical-start" | "medical" | "finance-start" | "finance" | null;

function DetailRow({ label, value }: { label: string; value: ReactNode }): JSX.Element {
  return (
    <div className="detail-row">
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

export function ClaimDetailPage(): JSX.Element {
  const { id } = useParams<{ id: string }>();
  const claimId = Number(id);
  const { user } = useAuth();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [claim, setClaim] = useState<ClaimDetail | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState<BusyAction>(null);
  const [uploading, setUploading] = useState<boolean>(false);

  const [policyComment, setPolicyComment] = useState<string>("");
  const [medicalComment, setMedicalComment] = useState<string>("");
  const [medicalAmount, setMedicalAmount] = useState<string>("");
  const [financeComment, setFinanceComment] = useState<string>("");
  const [financeAmount, setFinanceAmount] = useState<string>("");
  const [paymentType, setPaymentType] = useState<PaymentType>("ACTUAL");
  const [comment, setComment] = useState<string>("");

  const load = useCallback(
    async (signal?: AbortSignal): Promise<void> => {
      setLoading(true);
      setError(null);
      try {
        const data = await fetchClaim(claimId, signal);
        setClaim(data);
        setMedicalAmount(data.approved_amount ?? data.requested_amount ?? "");
        setFinanceAmount(data.approved_amount ?? data.requested_amount ?? "");
        if (data.payment_type) {
          setPaymentType(data.payment_type);
        }
      } catch (caught) {
        if (isRequestCanceled(caught) || signal?.aborted) {
          return;
        }
        setError(getApiErrorMessage(caught, "Не удалось загрузить заявку"));
      } finally {
        if (!signal?.aborted) {
          setLoading(false);
        }
      }
    },
    [claimId],
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const run = async (
    action: Exclude<BusyAction, null>,
    work: () => Promise<ClaimDetail>,
    successMessage: string,
  ): Promise<void> => {
    setBusy(action);
    setError(null);
    setNotice(null);
    try {
      const updated = await work();
      setClaim(updated);
      setNotice(successMessage);
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось выполнить действие"));
    } finally {
      setBusy(null);
    }
  };

  const handlePolicy = (approved: boolean): void => {
    void run(
      "policy",
      () => policyCheck(claimId, approved, policyComment),
      approved ? "Полис подтверждён, заявка передана врачу" : "Заявка отклонена",
    );
  };

  const handleMedical = (decision: "APPROVED" | "REJECTED"): void => {
    void run(
      "medical",
      () =>
        medicalDecision(claimId, {
          decision,
          comment: medicalComment,
          approved_amount: decision === "APPROVED" && medicalAmount !== "" ? medicalAmount : null,
        }),
      decision === "APPROVED" ? "Медицинское заключение сохранено" : "Заявка отклонена",
    );
  };

  const handleFinance = (decision: "APPROVED" | "REJECTED"): void => {
    void run(
      "finance",
      () =>
        financeDecision(claimId, {
          decision,
          payment_type: decision === "APPROVED" ? paymentType : undefined,
          approved_amount: decision === "APPROVED" ? financeAmount : undefined,
          comment: financeComment,
        }),
      decision === "APPROVED" ? "Сумма и тип оплаты согласованы" : "Заявка отклонена",
    );
  };

  const handleUpload = async (file: File): Promise<void> => {
    setUploading(true);
    setError(null);
    try {
      await uploadClaimFile(claimId, file);
      await load();
      setNotice("Документ загружен");
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось загрузить документ"));
    } finally {
      setUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  const handleDeleteFile = async (fileId: number): Promise<void> => {
    if (!window.confirm("Удалить документ из заявки?")) {
      return;
    }
    try {
      await deleteClaimFile(claimId, fileId);
      await load();
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось удалить документ"));
    }
  };

  const handleComment = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    if (comment.trim() === "") {
      return;
    }
    try {
      const updated = await addComment(claimId, comment.trim());
      setClaim(updated);
      setComment("");
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось добавить комментарий"));
    }
  };

  if (loading) {
    return <div className="page-loader">Загружаем заявку…</div>;
  }

  if (!claim || !user) {
    return (
      <div className="page">
        <div className="alert alert--error">{error ?? "Заявка не найдена"}</div>
        <Link className="button" to="/claims">
          К списку заявок
        </Link>
      </div>
    );
  }

  const isPatient = user.role === "patient";
  const isOperator = user.role === "operator" || user.role === "admin";
  const isDoctor = user.role === "doctor" || user.role === "admin";
  const isFinancier = user.role === "financier" || user.role === "admin";

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <div className="page-header-meta">
            <Link className="link-back" to="/claims">
              <Icon name="arrow-right" size={15} className="icon-flip" />
              Заявки
            </Link>
            <StatusBadge status={claim.status} size="large" />
          </div>
          <h1 className="mono">{claim.number}</h1>
          <p className="muted">
            Создана {formatDateTime(claim.created_at)} · {claim.author?.full_name ?? "Застрахованный"}
          </p>
        </div>
        {isPatient && claim.status === "DRAFT" ? (
          <div className="header-actions">
            <Link className="button" to={`/claims/${claim.id}/edit`}>
              Изменить
            </Link>
            <button
              type="button"
              className="button button--primary"
              disabled={busy === "submit"}
              onClick={() =>
                void run("submit", () => submitClaim(claim.id), "Заявка отправлена на проверку")
              }
            >
              <Icon name="upload" size={16} />
              {busy === "submit" ? "Отправляем…" : "Отправить заявку"}
            </button>
          </div>
        ) : null}
      </header>

      {error ? (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      ) : null}
      {notice ? (
        <div className="alert alert--success" role="status">
          {notice}
        </div>
      ) : null}

      <div className="detail-grid">
        <div className="detail-main">
          <SectionCard title="Сведения о заявке">
            <dl className="detail-list">
              <DetailRow label="Пациент" value={claim.author?.full_name ?? "—"} />
              <DetailRow label="Полис" value={claim.policy?.number ?? "не указан"} />
              <DetailRow label="Программа" value={claim.policy?.program_name ?? "—"} />
              <DetailRow label="Клиника" value={claim.medical_organization?.name ?? "—"} />
              <DetailRow label="Услуга" value={claim.service_description ?? "—"} />
              <DetailRow label="Диагноз" value={claim.diagnosis ?? "—"} />
              <DetailRow label="Заявленная сумма" value={formatMoney(claim.requested_amount)} />
              <DetailRow label="Согласованная сумма" value={formatMoney(claim.approved_amount)} />
              <DetailRow
                label="Тип оплаты"
                value={claim.payment_type ? PAYMENT_TYPE_LABELS[claim.payment_type] : "—"}
              />
              <DetailRow label="Комментарий пациента" value={claim.comment ?? "—"} />
            </dl>
          </SectionCard>

          {claim.policy_check_comment || claim.medical_comment || claim.finance_comment ? (
            <SectionCard title="Заключения по этапам">
              <div className="decision-list">
                {claim.policy_check_comment ? (
                  <div className="decision">
                    <span className="decision-title">Проверка полиса</span>
                    <p>{claim.policy_check_comment}</p>
                  </div>
                ) : null}
                {claim.medical_comment ? (
                  <div className="decision">
                    <span className="decision-title">Медицинская экспертиза</span>
                    <p>{claim.medical_comment}</p>
                  </div>
                ) : null}
                {claim.finance_comment ? (
                  <div className="decision">
                    <span className="decision-title">Финансовое согласование</span>
                    <p>{claim.finance_comment}</p>
                  </div>
                ) : null}
              </div>
            </SectionCard>
          ) : null}

          <SectionCard
            title="Документы"
            description="PDF, JPG или PNG до 10 МБ"
            actions={
              <div className="header-actions">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  hidden
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    if (file) {
                      void handleUpload(file);
                    }
                  }}
                />
                <button
                  type="button"
                  className="button button--ghost"
                  disabled={uploading}
                  onClick={() => fileInputRef.current?.click()}
                >
                  <Icon name="upload" size={16} />
                  {uploading ? "Загружаем…" : "Загрузить"}
                </button>
              </div>
            }
          >
            {claim.files.length === 0 ? (
              <p className="muted">Документы не приложены.</p>
            ) : (
              <ul className="file-list">
                {claim.files.map((file) => (
                  <li key={file.id} className="file-item">
                    <span className="file-icon">
                      <Icon name="file" size={18} />
                    </span>
                    <div className="file-meta">
                      <span>{file.original_name}</span>
                      <small>
                        {formatFileSize(file.size_bytes)} · {formatDateTime(file.created_at)}
                      </small>
                    </div>
                    <div className="file-actions">
                      <button
                        type="button"
                        className="icon-button"
                        aria-label="Скачать документ"
                        onClick={() => void downloadClaimFile(claim.id, file)}
                      >
                        <Icon name="download" size={17} />
                      </button>
                      {!isPatient || claim.status === "DRAFT" ? (
                        <button
                          type="button"
                          className="icon-button icon-button--danger"
                          aria-label="Удалить документ"
                          onClick={() => void handleDeleteFile(file.id)}
                        >
                          <Icon name="trash" size={17} />
                        </button>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </SectionCard>

          <SectionCard title="История и комментарии" description={`Записей: ${claim.history.length}`}>
            <ol className="timeline">
              {claim.history.map((entry) => (
                <li key={entry.id} className="timeline-item">
                  <span className="timeline-dot" data-status={entry.to_status} />
                  <div>
                    <div className="timeline-head">
                      <strong>{HISTORY_ACTION_LABELS[entry.action]}</strong>
                      <span className="muted">{formatDateTime(entry.created_at)}</span>
                    </div>
                    {entry.comment ? <p>{entry.comment}</p> : null}
                    {entry.from_status && entry.from_status !== entry.to_status ? (
                      <small className="muted">
                        {CLAIM_STATUS_LABELS[entry.from_status]} → {CLAIM_STATUS_LABELS[entry.to_status]}
                      </small>
                    ) : null}
                  </div>
                </li>
              ))}
            </ol>

            <form className="comment-form" onSubmit={(event) => void handleComment(event)}>
              <textarea
                value={comment}
                rows={2}
                maxLength={4000}
                placeholder="Добавить комментарий к заявке"
                onChange={(event) => setComment(event.target.value)}
              />
              <button type="submit" className="button" disabled={comment.trim() === ""}>
                Добавить
              </button>
            </form>
          </SectionCard>
        </div>

        <aside className="detail-side">
          <section className="card">
            <header className="card-header">
              <div>
                <h2>Текущий этап</h2>
                <p className="muted">{CLAIM_STATUS_LABELS[claim.status]}</p>
              </div>
            </header>
            <StatusBadge status={claim.status} size="large" />

            {isOperator && claim.status === "SUBMITTED" ? (
              <div className="action-block">
                <h3>Проверка полиса</h3>
                <label className="field">
                  <span>Комментарий</span>
                  <textarea
                    value={policyComment}
                    rows={2}
                    onChange={(event) => setPolicyComment(event.target.value)}
                    placeholder="Обязателен при отклонении"
                  />
                </label>
                <div className="action-buttons">
                  <button
                    type="button"
                    className="button button--primary"
                    disabled={busy === "policy"}
                    onClick={() => handlePolicy(true)}
                  >
                    <Icon name="check" size={16} />
                    Подтвердить
                  </button>
                  <button
                    type="button"
                    className="button button--danger-ghost"
                    disabled={busy === "policy"}
                    onClick={() => handlePolicy(false)}
                  >
                    Отклонить
                  </button>
                </div>
              </div>
            ) : null}

            {isDoctor && claim.status === "POLICY_CHECK_OK" ? (
              <div className="action-block">
                <h3>Медицинская экспертиза</h3>
                <button
                  type="button"
                  className="button button--primary button--block"
                  disabled={busy === "medical-start"}
                  onClick={() =>
                    void run(
                      "medical-start",
                      () => startMedicalReview(claim.id),
                      "Заявка взята в экспертизу",
                    )
                  }
                >
                  Взять в работу
                </button>
              </div>
            ) : null}

            {isDoctor && (claim.status === "MEDICAL_REVIEW" || claim.status === "POLICY_CHECK_OK") ? (
              <div className="action-block">
                <label className="field">
                  <span>Заключение</span>
                  <textarea
                    value={medicalComment}
                    rows={3}
                    onChange={(event) => setMedicalComment(event.target.value)}
                    placeholder="Обоснование решения"
                  />
                </label>
                <label className="field">
                  <span>Согласованная сумма, ₽</span>
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={medicalAmount}
                    onChange={(event) => setMedicalAmount(event.target.value)}
                  />
                </label>
                <div className="action-buttons">
                  <button
                    type="button"
                    className="button button--primary"
                    disabled={busy === "medical"}
                    onClick={() => handleMedical("APPROVED")}
                  >
                    Одобрить
                  </button>
                  <button
                    type="button"
                    className="button button--danger-ghost"
                    disabled={busy === "medical"}
                    onClick={() => handleMedical("REJECTED")}
                  >
                    Отклонить
                  </button>
                </div>
              </div>
            ) : null}

            {isFinancier && claim.status === "APPROVED" ? (
              <div className="action-block">
                <h3>Финансовое согласование</h3>
                <button
                  type="button"
                  className="button button--primary button--block"
                  disabled={busy === "finance-start"}
                  onClick={() =>
                    void run(
                      "finance-start",
                      () => startFinanceReview(claim.id, financeComment),
                      "Заявка принята в финансовый анализ",
                    )
                  }
                >
                  Принять в работу
                </button>
              </div>
            ) : null}

            {isFinancier && (claim.status === "FINANCE_REVIEW" || claim.status === "FINANCE_APPROVED") ? (
              <div className="action-block">
                <label className="field">
                  <span>Тип оплаты</span>
                  <select
                    value={paymentType}
                    onChange={(event) => setPaymentType(event.target.value as PaymentType)}
                  >
                    <option value="ACTUAL">Фактовая</option>
                    <option value="ADVANCE">Авансовая</option>
                  </select>
                </label>
                <label className="field">
                  <span>Сумма к оплате, ₽</span>
                  <input
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={financeAmount}
                    onChange={(event) => setFinanceAmount(event.target.value)}
                  />
                </label>
                <label className="field">
                  <span>Комментарий</span>
                  <textarea
                    value={financeComment}
                    rows={2}
                    onChange={(event) => setFinanceComment(event.target.value)}
                  />
                </label>
                <div className="action-buttons">
                  <button
                    type="button"
                    className="button button--primary"
                    disabled={busy === "finance"}
                    onClick={() => handleFinance("APPROVED")}
                  >
                    Согласовать
                  </button>
                  <button
                    type="button"
                    className="button button--danger-ghost"
                    disabled={busy === "finance"}
                    onClick={() => handleFinance("REJECTED")}
                  >
                    Отклонить
                  </button>
                </div>
              </div>
            ) : null}

            {claim.status === "FINANCE_APPROVED" ? (
              <p className="muted action-note">
                Заявка ожидает формирования реестра оплаты медицинской организации.
              </p>
            ) : null}

            {claim.status === "PAID" ? (
              <p className="muted action-note">
                Оплата произведена {formatDate(claim.paid_at)}.
              </p>
            ) : null}
          </section>

          <section className="card">
            <header className="card-header">
              <div>
                <h2>Хронология</h2>
              </div>
            </header>
            <dl className="detail-list detail-list--compact">
              <DetailRow label="Отправлена" value={formatDateTime(claim.submitted_at)} />
              <DetailRow label="Полис проверен" value={formatDateTime(claim.policy_checked_at)} />
              <DetailRow label="Экспертиза" value={formatDateTime(claim.medical_decision_at)} />
              <DetailRow label="Согласована" value={formatDateTime(claim.financed_at)} />
              <DetailRow label="Оплачена" value={formatDateTime(claim.paid_at)} />
            </dl>
          </section>
        </aside>
      </div>
    </div>
  );
}

/** Medical organization directory used by claim forms and registries. */

import { useCallback, useEffect, useState, type FormEvent } from "react";

import { isRequestCanceled } from "@/api/cancel";
import { getApiErrorMessage } from "@/api/client";
import { createOrganization, fetchOrganizations, updateOrganization } from "@/api/organizations";
import { Modal } from "@/shared/Modal";
import type { MedicalOrganization, MedicalOrganizationPayload } from "@/types";

interface OrganizationFormProps {
  initial: MedicalOrganization | null;
  onClose: () => void;
  onSaved: () => void;
}

function OrganizationForm({ initial, onClose, onSaved }: OrganizationFormProps): JSX.Element {
  const [name, setName] = useState<string>(initial?.name ?? "");
  const [inn, setInn] = useState<string>(initial?.inn ?? "");
  const [address, setAddress] = useState<string>(initial?.address ?? "");
  const [contactEmail, setContactEmail] = useState<string>(initial?.contact_email ?? "");
  const [isActive, setIsActive] = useState<boolean>(initial?.is_active ?? true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);

    const payload: MedicalOrganizationPayload = {
      name: name.trim(),
      inn: inn.trim() === "" ? null : inn.trim(),
      address: address.trim() === "" ? null : address.trim(),
      contact_email: contactEmail.trim() === "" ? null : contactEmail.trim(),
      is_active: isActive,
    };

    setSubmitting(true);
    try {
      if (initial) {
        await updateOrganization(initial.id, payload);
      } else {
        await createOrganization(payload);
      }
      onSaved();
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось сохранить организацию"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal title={initial ? initial.name : "Новая медицинская организация"} onClose={onClose}>
      {error ? <div className="alert alert--error">{error}</div> : null}
      <form className="form" onSubmit={handleSubmit}>
        <label className="field">
          <span>Название</span>
          <input
            type="text"
            value={name}
            required
            minLength={2}
            maxLength={255}
            onChange={(event) => setName(event.target.value)}
          />
        </label>
        <div className="form-row">
          <label className="field">
            <span>ИНН</span>
            <input
              type="text"
              value={inn}
              maxLength={12}
              onChange={(event) => setInn(event.target.value)}
              placeholder="10 или 12 цифр"
            />
          </label>
          <label className="field">
            <span>Email</span>
            <input
              type="email"
              value={contactEmail}
              onChange={(event) => setContactEmail(event.target.value)}
            />
          </label>
        </div>
        <label className="field">
          <span>Адрес</span>
          <input
            type="text"
            value={address}
            maxLength={500}
            onChange={(event) => setAddress(event.target.value)}
          />
        </label>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={isActive}
            onChange={(event) => setIsActive(event.target.checked)}
          />
          <span>Организация принимает заявки</span>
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

export function OrganizationsPage(): JSX.Element {
  const [items, setItems] = useState<MedicalOrganization[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState<number>(0);
  const [formState, setFormState] = useState<{ open: boolean; organization: MedicalOrganization | null }>(
    { open: false, organization: null },
  );

  const load = useCallback(async (signal: AbortSignal): Promise<void> => {
    setLoading(true);
    setError(null);
    try {
      setItems(await fetchOrganizations(signal, true));
    } catch (caught) {
      if (isRequestCanceled(caught) || signal.aborted) {
        return;
      }
      setError(getApiErrorMessage(caught, "Не удалось загрузить организации"));
    } finally {
      if (!signal.aborted) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load, reloadKey]);

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Медицинские организации</h1>
          <p className="muted">Клиники, доступные пациентам при оформлении заявки.</p>
        </div>
        <button
          type="button"
          className="button button--primary"
          onClick={() => setFormState({ open: true, organization: null })}
        >
          Новая организация
        </button>
      </header>

      {error ? <div className="alert alert--error">{error}</div> : null}

      {loading ? (
        <div className="page-loader">Загружаем организации…</div>
      ) : items.length > 0 ? (
        <div className="card-grid">
          {items.map((organization) => (
            <article key={organization.id} className="card card--compact">
              <header className="card-header">
                <div>
                  <h2>{organization.name}</h2>
                  <p className="muted">
                    {organization.address ?? "Адрес не указан"}
                  </p>
                </div>
                <span className={organization.is_active ? "chip chip--success" : "chip"}>
                  {organization.is_active ? "Активна" : "Не принимает"}
                </span>
              </header>
              <dl className="detail-list detail-list--compact">
                <div className="detail-row">
                  <dt>ИНН</dt>
                  <dd>{organization.inn ?? "—"}</dd>
                </div>
                <div className="detail-row">
                  <dt>Email</dt>
                  <dd>{organization.contact_email ?? "—"}</dd>
                </div>
              </dl>
              <div className="card-actions">
                <button
                  type="button"
                  className="button button--ghost"
                  onClick={() => setFormState({ open: true, organization })}
                >
                  Изменить
                </button>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <div className="card">
          <p className="muted">Организаций пока нет. Добавьте первую клинику.</p>
        </div>
      )}

      {formState.open ? (
        <OrganizationForm
          initial={formState.organization}
          onClose={() => setFormState({ open: false, organization: null })}
          onSaved={() => {
            setFormState({ open: false, organization: null });
            setReloadKey((current) => current + 1);
          }}
        />
      ) : null}
    </div>
  );
}

/** Разбор пользовательского ввода в идентификатор заявки. */

const CLAIM_NUMBER_PATTERN = /^CLM-(\d{4})-(\d{6})$/i;

/**
 * Преобразует ID или номер заявки в идентификатор.
 *
 * Поддерживаются два формата: целое число (`12`) и номер `CLM-ГГГГ-NNNNNN`.
 * Во втором случае идентификатор — последние шесть цифр, как в схеме нумерации backend.
 */
export function resolveClaimId(raw: string): number | null {
  const value = raw.trim();
  if (/^\d+$/.test(value)) {
    return Number(value);
  }
  const match = CLAIM_NUMBER_PATTERN.exec(value);
  return match ? Number(match[2]) : null;
}

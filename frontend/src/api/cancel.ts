/** Утилиты отмены запросов. */

import axios from "axios";

/**
 * Проверяет, что ошибка — это отмена запроса (AbortController или отмена axios).
 *
 * Отмену не нужно показывать пользователю как сбой: запрос устарел, потому что
 * изменился фильтр или компонент размонтирован.
 */
export function isRequestCanceled(error: unknown): boolean {
  if (axios.isCancel(error)) {
    return true;
  }
  return error instanceof Error && error.name === "CanceledError";
}

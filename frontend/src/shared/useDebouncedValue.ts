/** Переиспользуемые хуки интерфейса. */

import { useEffect, useState } from "react";

/**
 * Возвращает значение, обновляемое не чаще указанной задержки.
 *
 * Используется для поиска: пока пользователь печатает, запросы не уходят на сервер,
 * а после паузы выполняется один запрос с актуальной строкой.
 */
export function useDebouncedValue<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState<T>(value);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delayMs);
    return () => window.clearTimeout(timer);
  }, [value, delayMs]);

  return debounced;
}

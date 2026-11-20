/** Граница ошибок: не даёт приложению показать белый экран при сбое рендера. */

import { Component, type ErrorInfo, type ReactNode } from "react";

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Ошибку фиксируем в консоли: у MVP нет внешнего сборщика логов.
    console.error("Необработанная ошибка интерфейса", error, info.componentStack);
  }

  private readonly handleReload = (): void => {
    window.location.assign("/dashboard");
  };

  render(): ReactNode {
    if (!this.state.hasError) {
      return this.props.children;
    }

    return (
      <div className="error-boundary" role="alert">
        <div className="card">
          <h1>Что-то пошло не так</h1>
          <p className="muted">
            Раздел не удалось отобразить. Данные не потеряны — попробуйте вернуться на рабочий стол.
          </p>
          <div className="card-actions">
            <button type="button" className="button button--primary" onClick={this.handleReload}>
              На рабочий стол
            </button>
            <button type="button" className="button" onClick={() => window.location.reload()}>
              Обновить страницу
            </button>
          </div>
        </div>
      </div>
    );
  }
}

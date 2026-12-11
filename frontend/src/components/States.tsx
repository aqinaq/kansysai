import { useTranslation } from 'react-i18next'
import { ApiError } from '../api/client'

// Loading, empty and error states, used on every screen (NFR-08).

export function Loading() {
  const { t } = useTranslation()
  return (
    <p className="state" role="status" aria-live="polite">
      {t('state.loading')}
    </p>
  )
}

export function Empty({ children }: { children: React.ReactNode }) {
  return <div className="state empty">{children}</div>
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { t } = useTranslation()
  const message =
    error instanceof ApiError
      ? error.message
      : error instanceof TypeError
        ? t('state.offline')
        : t('state.error')
  return (
    <div className="state error" role="alert">
      <p>{message}</p>
      {onRetry && (
        <button className="btn" onClick={onRetry}>
          {t('state.retry')}
        </button>
      )}
    </div>
  )
}

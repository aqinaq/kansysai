import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { LanguageSwitcher } from '../components/LanguageSwitcher'

// Placeholder screen; the real form, field errors and silent refresh come in FE-11.
export function LoginPage() {
  const { t } = useTranslation()
  return (
    <div className="auth">
      <div className="card">
        <div className="logo">
          <b>K</b> {t('app.name')}
        </div>
        <p className="muted">{t('app.tagline')}</p>
        <h1>{t('auth.loginTitle')}</h1>
        <p className="muted small">
          {t('auth.noAccount')} <Link to="/register">{t('auth.register')}</Link>
        </p>
        <LanguageSwitcher />
      </div>
    </div>
  )
}

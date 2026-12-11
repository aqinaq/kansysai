import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { login } from '../api/endpoints'
import { ME_KEY } from '../auth/session'
import { Field } from '../components/Form'
import { errorText } from '../i18n/errors'
import { LanguageSwitcher } from '../components/LanguageSwitcher'

export function LoginPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const location = useLocation()
  const queryClient = useQueryClient()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  // Where the user was going before being sent to /login (set by RequireAuth).
  const from = (location.state as { from?: { pathname: string } } | null)?.from?.pathname

  const mutation = useMutation({
    mutationFn: () => login(email, password),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ME_KEY })
      navigate(from ?? '/projects', { replace: true })
    },
  })

  return (
    <div className="auth">
      <form
        className="card"
        onSubmit={(e) => {
          e.preventDefault()
          mutation.mutate()
        }}
      >
        <div className="logo">
          <b>K</b> {t('app.name')}
        </div>
        <p className="muted">{t('app.tagline')}</p>
        <h1>{t('auth.loginTitle')}</h1>
        {mutation.isError && (
          <p className="form-error" role="alert">
            {errorText(mutation.error, t)}
          </p>
        )}
        <Field
          label={t('auth.email')}
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <Field
          label={t('auth.password')}
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <button className="btn" disabled={mutation.isPending}>
          {mutation.isPending ? t('state.loading') : t('auth.login')}
        </button>
        <p className="muted small">
          {t('auth.noAccount')} <Link to="/register">{t('auth.register')}</Link>
        </p>
        <LanguageSwitcher />
      </form>
    </div>
  )
}

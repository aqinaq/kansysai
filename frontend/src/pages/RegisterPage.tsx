import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate } from 'react-router-dom'
import { ApiError } from '../api/client'
import { login, register } from '../api/endpoints'
import type { Language } from '../api/types'
import { ME_KEY } from '../auth/session'
import { Field } from '../components/Form'
import { errorText, fieldErrorTexts } from '../i18n/errors'
import { LanguageSwitcher } from '../components/LanguageSwitcher'

const MIN_PASSWORD = 8

export function RegisterPage() {
  const { t, i18n } = useTranslation()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [form, setForm] = useState({ full_name: '', email: '', password: '' })
  const [localErrors, setLocalErrors] = useState<Record<string, string>>({})

  const mutation = useMutation({
    mutationFn: async () => {
      await register({
        ...form,
        // Language and time zone come from the browser; the time zone is needed later
        // to turn "до пятницы" into a real deadline.
        preferred_language: (i18n.resolvedLanguage ?? 'ru') as Language,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      })
      await login(form.email, form.password) // log straight in after registering
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ME_KEY })
      navigate('/projects', { replace: true })
    },
  })

  // Errors checked in the browser first, then errors returned by the API for a field.
  const errors = { ...fieldErrorTexts(mutation.error, t), ...localErrors }
  const hasFieldError =
    mutation.error instanceof ApiError && Object.keys(mutation.error.fieldErrors).length > 0
  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [key]: e.target.value })

  function submit(e: React.FormEvent) {
    e.preventDefault()
    const next: Record<string, string> = {}
    if (!form.full_name.trim()) next.full_name = t('errors.required')
    if (!/^\S+@\S+\.\S+$/.test(form.email)) next.email = t('errors.invalidEmail')
    if (form.password.length < MIN_PASSWORD)
      next.password = t('errors.passwordTooShort', { count: MIN_PASSWORD })
    setLocalErrors(next)
    if (Object.keys(next).length === 0) mutation.mutate()
  }

  return (
    <div className="auth">
      <form className="card" onSubmit={submit} noValidate>
        <div className="logo">
          <b>K</b> {t('app.name')}
        </div>
        <h1>{t('auth.registerTitle')}</h1>
        {mutation.isError && !hasFieldError && (
          <p className="form-error" role="alert">
            {errorText(mutation.error, t)}
          </p>
        )}
        <Field
          label={t('auth.fullName')}
          autoComplete="name"
          value={form.full_name}
          onChange={set('full_name')}
          error={errors.full_name}
        />
        <Field
          label={t('auth.email')}
          type="email"
          autoComplete="email"
          value={form.email}
          onChange={set('email')}
          error={errors.email}
        />
        <Field
          label={t('auth.password')}
          type="password"
          autoComplete="new-password"
          value={form.password}
          onChange={set('password')}
          error={errors.password}
        />
        <button className="btn" disabled={mutation.isPending}>
          {mutation.isPending ? t('state.loading') : t('auth.register')}
        </button>
        <p className="muted small">
          {t('auth.haveAccount')} <Link to="/login">{t('auth.login')}</Link>
        </p>
        <LanguageSwitcher />
      </form>
    </div>
  )
}

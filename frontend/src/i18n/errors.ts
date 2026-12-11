// Turns API errors into translated text for the user.
import type { TFunction } from 'i18next'
import { ApiError } from '../api/client'

// API error code -> translated text (errors.<code> in the locale files); unknown codes get a generic text.
export function errorText(err: unknown, t: TFunction): string {
  if (err instanceof ApiError) {
    const key = `errors.${err.code}`
    const text = t(key)
    return text === key ? t('state.error') : text
  }
  return err instanceof TypeError ? t('state.offline') : t('state.error')
}

// Field errors from the API, translated by code: { email: "This email is already registered" }.
export function fieldErrorTexts(err: unknown, t: TFunction): Record<string, string> {
  if (!(err instanceof ApiError)) return {}
  const fields = Object.keys(err.fieldErrors)
  return Object.fromEntries(fields.map((f) => [f, errorText(err, t)]))
}

import i18n from 'i18next'
import LanguageDetector from 'i18next-browser-languagedetector'
import { initReactI18next } from 'react-i18next'
import en from './locales/en.json'
import kk from './locales/kk.json'
import ru from './locales/ru.json'

export const LANGUAGES = ['kk', 'ru', 'en'] as const
export type Language = (typeof LANGUAGES)[number]

// Registered before init so the first language also sets <html lang>.
i18n.on('languageChanged', (lng) => {
  document.documentElement.lang = lng
})

void i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: { kk: { translation: kk }, ru: { translation: ru }, en: { translation: en } },
    supportedLngs: LANGUAGES,
    fallbackLng: 'ru',
    interpolation: { escapeValue: false },
    // FR-16 AC1: the chosen language is remembered between visits.
    detection: { order: ['localStorage', 'navigator'], caches: ['localStorage'] },
  })

export default i18n

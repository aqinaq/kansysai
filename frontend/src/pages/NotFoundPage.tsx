import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'

export function NotFoundPage() {
  const { t } = useTranslation()
  return (
    <section className="state">
      <h1>{t('notFound.title')}</h1>
      <Link to="/projects">{t('notFound.back')}</Link>
    </section>
  )
}

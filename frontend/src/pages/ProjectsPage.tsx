import { useTranslation } from 'react-i18next'
import { Empty } from '../components/States'

// Placeholder; workspace and project selection against the real API comes in FE-11.
export function ProjectsPage() {
  const { t } = useTranslation()
  return (
    <section>
      <h1>{t('projects.title')}</h1>
      <Empty>{t('projects.empty')}</Empty>
    </section>
  )
}

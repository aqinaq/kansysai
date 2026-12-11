import { useTranslation } from 'react-i18next'
import { Empty } from '../components/States'

export function BoardPage() {
  const { t } = useTranslation()
  return (
    <section>
      <h1>{t('board.title')}</h1>
      <Empty>{t('board.notReady')}</Empty>
    </section>
  )
}

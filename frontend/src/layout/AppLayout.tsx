import { NavLink, Outlet } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { LanguageSwitcher } from '../components/LanguageSwitcher'

// Layout ported from the October prototype: left sidebar with logo, navigation and settings; content on the right.
export function AppLayout() {
  const { t } = useTranslation()
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="logo">
          <b>K</b> {t('app.name')}
        </div>
        <nav className="nav" aria-label={t('nav.menu')}>
          <p className="navlabel">{t('nav.menu')}</p>
          <NavLink to="/projects">{t('nav.projects')}</NavLink>
        </nav>
        <div className="sidebar-bottom">
          <LanguageSwitcher />
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}

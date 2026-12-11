import { useQueryClient } from '@tanstack/react-query'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { logout } from '../api/endpoints'
import { useMe } from '../auth/session'
import { LanguageSwitcher } from '../components/LanguageSwitcher'

// Layout ported from the October prototype: left sidebar with logo, navigation and settings; content on the right.
export function AppLayout() {
  const { t } = useTranslation()
  const me = useMe()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  async function onLogout() {
    await logout().catch(() => undefined) // log out locally even if the server call fails
    queryClient.clear() // drop every cached answer of this user
    navigate('/login', { replace: true })
  }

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
          {me.data && <p className="user">{me.data.full_name}</p>}
          <LanguageSwitcher />
          <button className="btn-link" onClick={() => void onLogout()}>
            {t('nav.logout')}
          </button>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}

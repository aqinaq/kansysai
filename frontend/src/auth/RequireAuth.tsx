// Route guard: logged-out users are sent to /login, and come back to the same page after logging in.
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { ErrorState, Loading } from '../components/States'
import { isUnauthorized, useMe } from './session'

export function RequireAuth() {
  const me = useMe()
  const location = useLocation()
  if (me.isPending) return <Loading />
  if (isUnauthorized(me.error)) return <Navigate to="/login" replace state={{ from: location }} />
  if (me.isError) return <ErrorState error={me.error} onRetry={() => void me.refetch()} />
  return <Outlet />
}

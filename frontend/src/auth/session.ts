// Who is logged in. Used by the route guard, the sidebar and the members screen.
import { useQuery } from '@tanstack/react-query'
import { ApiError } from '../api/client'
import { getMe } from '../api/endpoints'

export const ME_KEY = ['me'] as const

// After a page reload the access token (kept in memory) is gone. The first /users/me call gets 401,
// the API client refreshes from the cookie and repeats the call, so the user stays logged in.
export function useMe() {
  return useQuery({ queryKey: ME_KEY, queryFn: getMe, retry: false })
}

export const isUnauthorized = (err: unknown) => err instanceof ApiError && err.status === 401

import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query'
import { ApiError } from './client'

// A 401 that survives the refresh attempt means the session is over (logged out elsewhere,
// refresh token expired). Re-check /users/me; when that fails too, RequireAuth sends the user to /login.
function onError(err: unknown, key?: readonly unknown[]) {
  if (err instanceof ApiError && err.status === 401 && key?.[0] !== 'me') {
    void queryClient.invalidateQueries({ queryKey: ['me'] })
  }
}

export const queryClient: QueryClient = new QueryClient({
  queryCache: new QueryCache({ onError: (err, query) => onError(err, query.queryKey) }),
  mutationCache: new MutationCache({ onError: (err) => onError(err) }),
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      // Don't retry 4xx answers; they won't change by asking again.
      retry: (count, err) => !(err instanceof ApiError && err.status < 500) && count < 2,
    },
  },
})

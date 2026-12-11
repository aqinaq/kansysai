import { api, setAccessToken } from './client'
import type { Project, TokenResponse, User, Uuid, Workspace } from './types'

export async function login(email: string, password: string) {
  const data = await api<TokenResponse>('/auth/login', {
    method: 'POST',
    body: { email, password },
    retryOnUnauthorized: false,
  })
  setAccessToken(data.access_token)
}

export async function logout() {
  try {
    await api<void>('/auth/logout', { method: 'POST', retryOnUnauthorized: false })
  } finally {
    setAccessToken(null)
  }
}

export const getMe = () => api<User>('/me')
export const listWorkspaces = () => api<Workspace[]>('/workspaces')
export const listProjects = (workspaceId: Uuid) =>
  api<Project[]>(`/workspaces/${workspaceId}/projects`)

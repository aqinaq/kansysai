// One function per BE-06 endpoint the frontend uses. Paths are relative to /api/v1.
import { api, setAccessToken } from './client'
import type {
  Project,
  ProjectMember,
  ProjectRole,
  RegisterBody,
  TokenResponse,
  User,
  Uuid,
  Workspace,
  WorkspaceMember,
} from './types'

// --- Authentication (BE-06 §Authentication) ---

export async function login(email: string, password: string) {
  const data = await api<TokenResponse>('/auth/login', {
    method: 'POST',
    body: { email, password },
    retryOnUnauthorized: false,
  })
  setAccessToken(data.access_token)
}

export const register = (body: RegisterBody) =>
  api<User>('/auth/register', { method: 'POST', body, retryOnUnauthorized: false })

export async function logout() {
  try {
    await api<void>('/auth/logout', { method: 'POST', retryOnUnauthorized: false })
  } finally {
    setAccessToken(null)
  }
}

export const getMe = () => api<User>('/users/me')

// --- Workspaces ---

export const listWorkspaces = () => api<Workspace[]>('/workspaces')
export const createWorkspace = (name: string) =>
  api<Workspace>('/workspaces', { method: 'POST', body: { name } })
export const listWorkspaceMembers = (workspaceId: Uuid) =>
  api<WorkspaceMember[]>(`/workspaces/${workspaceId}/members`)

// --- Projects and project members ---

export const listProjects = (workspaceId: Uuid) =>
  api<Project[]>(`/workspaces/${workspaceId}/projects`)
export const createProject = (workspaceId: Uuid, body: { name: string; description?: string }) =>
  api<Project>(`/workspaces/${workspaceId}/projects`, { method: 'POST', body })
export const getProject = (projectId: Uuid) => api<Project>(`/projects/${projectId}`)

export const listProjectMembers = (projectId: Uuid) =>
  api<ProjectMember[]>(`/projects/${projectId}/members`)
export const addProjectMember = (projectId: Uuid, userId: Uuid, role: ProjectRole) =>
  api<ProjectMember>(`/projects/${projectId}/members`, {
    method: 'POST',
    body: { user_id: userId, role },
  })
export const removeProjectMember = (projectId: Uuid, userId: Uuid) =>
  api<void>(`/projects/${projectId}/members/${userId}`, { method: 'DELETE' })

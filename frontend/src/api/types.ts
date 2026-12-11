// Hand-written from BE-06 until the backend serves /api/v1/openapi.json.
// Then run `npm run gen:api` and switch these to the generated schema types.

export type Uuid = string
export type Language = 'kk' | 'ru' | 'en'
export type WorkspaceRole = 'owner' | 'admin' | 'member'
export type ProjectRole = 'manager' | 'member' | 'viewer'
export type Priority = 'low' | 'medium' | 'high' | 'urgent'

export interface User {
  id: Uuid
  email: string
  full_name: string
  preferred_language: Language
  timezone: string
}

export interface RegisterBody {
  email: string
  password: string
  full_name: string
  preferred_language: Language
  timezone: string
}

export interface TokenResponse {
  access_token: string
}

// `role` is the current user's role in this workspace.
export interface Workspace {
  id: Uuid
  name: string
  role: WorkspaceRole
}

export interface Project {
  id: Uuid
  workspace_id: Uuid
  name: string
  description: string | null
}

export interface WorkspaceMember {
  user_id: Uuid
  full_name: string
  email: string
  role: WorkspaceRole
}

export interface ProjectMember {
  user_id: Uuid
  full_name: string
  email: string
  role: ProjectRole
}

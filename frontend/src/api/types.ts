// Hand-written from BE-06 until the backend serves /api/v1/openapi.json.
// Then run `npm run gen:api` and switch these to the generated schema types.

export type Uuid = string
export type Role = 'owner' | 'member'
export type Priority = 'low' | 'medium' | 'high' | 'urgent'

export interface User {
  id: Uuid
  email: string
  display_name: string
}

export interface Workspace {
  id: Uuid
  name: string
  role: Role
}

export interface Project {
  id: Uuid
  workspace_id: Uuid
  name: string
  timezone: string
}

export interface TokenResponse {
  access_token: string
}

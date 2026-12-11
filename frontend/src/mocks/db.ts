// In-memory stand-in for the backend database, used only while VITE_MOCK_API=true.
// Saved to localStorage so data survives a page reload. Reset: localStorage.removeItem('kansysai-mock-db').
import type { Language, ProjectRole, WorkspaceRole } from '../api/types'

export interface MockUser {
  id: string
  email: string
  password: string // plain text is fine here: this is fake data in the browser, never a real backend
  full_name: string
  preferred_language: Language
  timezone: string
}

export interface MockDb {
  users: MockUser[]
  workspaces: { id: string; name: string }[]
  workspaceMembers: { workspace_id: string; user_id: string; role: WorkspaceRole }[]
  projects: { id: string; workspace_id: string; name: string; description: string | null }[]
  projectMembers: { project_id: string; user_id: string; role: ProjectRole }[]
  // Simulates the httpOnly refresh cookie: which user is logged in on this browser.
  sessionUserId: string | null
}

const KEY = 'kansysai-mock-db'

// Demo data: log in as demo@kansys.ai / demo1234. Names match the supervisor's AI cases (Daniyar, Aruzhan, Ali).
function seed(): MockDb {
  const user = (id: string, email: string, full_name: string): MockUser => ({
    id,
    email,
    password: 'demo1234',
    full_name,
    preferred_language: 'ru',
    timezone: 'Asia/Almaty',
  })
  return {
    users: [
      user('u-demo', 'demo@kansys.ai', 'Demo User'),
      user('u-daniyar', 'daniyar@kansys.ai', 'Данияр Ахметов'),
      user('u-aruzhan', 'aruzhan@kansys.ai', 'Аружан Серикова'),
      user('u-ali', 'ali@kansys.ai', 'Али Нурланов'),
    ],
    workspaces: [{ id: 'w-1', name: 'Diploma team' }],
    workspaceMembers: [
      { workspace_id: 'w-1', user_id: 'u-demo', role: 'owner' },
      { workspace_id: 'w-1', user_id: 'u-daniyar', role: 'member' },
      { workspace_id: 'w-1', user_id: 'u-aruzhan', role: 'member' },
      { workspace_id: 'w-1', user_id: 'u-ali', role: 'member' },
    ],
    projects: [
      { id: 'p-1', workspace_id: 'w-1', name: 'KanSysAI MVP', description: 'Voice-driven Kanban' },
    ],
    projectMembers: [
      { project_id: 'p-1', user_id: 'u-demo', role: 'manager' },
      { project_id: 'p-1', user_id: 'u-daniyar', role: 'member' },
    ],
    sessionUserId: null,
  }
}

export function loadDb(): MockDb {
  const saved = localStorage.getItem(KEY)
  return saved ? (JSON.parse(saved) as MockDb) : seed()
}

export function saveDb(db: MockDb) {
  localStorage.setItem(KEY, JSON.stringify(db))
}

export const newId = () => crypto.randomUUID()

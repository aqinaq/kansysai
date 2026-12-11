// Fake API answering like the BE-06 spec: same paths, same JSON shapes, same error format
// { error: { code, message, details } }. Lets the frontend be built before the backend exists.
import { http, HttpResponse } from 'msw/http'
import { loadDb, newId, saveDb, type MockDb } from './db'

const API = '/api/v1'

const error = (status: number, code: string, message: string, field?: string) =>
  HttpResponse.json({ error: { code, message, details: field ? { field } : null } }, { status })

// Access tokens look like "mock-<userId>". Returns the user, or null if the token is missing.
function currentUserId(request: Request, db: MockDb): string | null {
  const token = request.headers.get('Authorization')?.replace('Bearer ', '')
  const id = token?.startsWith('mock-') ? token.slice(5) : null
  return id && db.users.some((u) => u.id === id) ? id : null
}

const unauthorized = () => error(401, 'unauthorized', 'Missing or invalid token')
// BE-06: inaccessible resources return 404 so their existence is not revealed.
const notFound = () => error(404, 'not_found', 'Not found')

const isWorkspaceMember = (db: MockDb, workspaceId: string, userId: string) =>
  db.workspaceMembers.find((m) => m.workspace_id === workspaceId && m.user_id === userId)

function projectAccess(db: MockDb, projectId: string, userId: string) {
  const project = db.projects.find((p) => p.id === projectId)
  if (!project) return null
  const wsRole = isWorkspaceMember(db, project.workspace_id, userId)?.role
  const pRole = db.projectMembers.find(
    (m) => m.project_id === projectId && m.user_id === userId,
  )?.role
  // Workspace owners and admins have manager rights in every project (BE-06 roles).
  const canManage = wsRole === 'owner' || wsRole === 'admin' || pRole === 'manager'
  if (!pRole && !canManage) return null
  return { project, canManage }
}

function withUser(
  m: MockDb['projectMembers'][number] | MockDb['workspaceMembers'][number],
  db: MockDb,
) {
  const u = db.users.find((x) => x.id === m.user_id)!
  return { user_id: u.id, full_name: u.full_name, email: u.email, role: m.role }
}

export const handlers = [
  // --- Auth ---
  http.post(`${API}/auth/register`, async ({ request }) => {
    const db = loadDb()
    const body = (await request.json()) as Record<string, string>
    if (!body.email?.includes('@')) return error(400, 'validation_error', 'Invalid email', 'email')
    if ((body.password ?? '').length < 8)
      return error(400, 'validation_error', 'Password too short', 'password')
    if (!body.full_name?.trim()) return error(400, 'validation_error', 'Name required', 'full_name')
    if (db.users.some((u) => u.email === body.email.toLowerCase()))
      return error(409, 'email_taken', 'Email already registered', 'email')
    const user = {
      id: newId(),
      email: body.email.toLowerCase(),
      password: body.password,
      full_name: body.full_name.trim(),
      preferred_language: (body.preferred_language ?? 'ru') as 'ru',
      timezone: body.timezone ?? 'Asia/Almaty',
    }
    db.users.push(user)
    saveDb(db)
    const { password: _password, ...publicUser } = user
    return HttpResponse.json(publicUser, { status: 201 })
  }),

  http.post(`${API}/auth/login`, async ({ request }) => {
    const db = loadDb()
    const { email, password } = (await request.json()) as { email: string; password: string }
    const user = db.users.find((u) => u.email === email?.toLowerCase() && u.password === password)
    if (!user) return error(401, 'invalid_credentials', 'Wrong email or password')
    db.sessionUserId = user.id
    saveDb(db)
    return HttpResponse.json({ access_token: `mock-${user.id}` })
  }),

  http.post(`${API}/auth/refresh`, () => {
    const db = loadDb()
    if (!db.sessionUserId) return unauthorized()
    return HttpResponse.json({ access_token: `mock-${db.sessionUserId}` })
  }),

  http.post(`${API}/auth/logout`, () => {
    const db = loadDb()
    db.sessionUserId = null
    saveDb(db)
    return new HttpResponse(null, { status: 204 })
  }),

  http.get(`${API}/users/me`, ({ request }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    const { password: _password, ...user } = db.users.find((u) => u.id === id)!
    return HttpResponse.json(user)
  }),

  // --- Workspaces ---
  http.get(`${API}/workspaces`, ({ request }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    return HttpResponse.json(
      db.workspaceMembers
        .filter((m) => m.user_id === id)
        .map((m) => ({ ...db.workspaces.find((w) => w.id === m.workspace_id)!, role: m.role })),
    )
  }),

  http.post(`${API}/workspaces`, async ({ request }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    const { name } = (await request.json()) as { name: string }
    if (!name?.trim()) return error(400, 'validation_error', 'Name required', 'name')
    const ws = { id: newId(), name: name.trim() }
    db.workspaces.push(ws)
    db.workspaceMembers.push({ workspace_id: ws.id, user_id: id, role: 'owner' })
    saveDb(db)
    return HttpResponse.json({ ...ws, role: 'owner' }, { status: 201 })
  }),

  http.get(`${API}/workspaces/:id/members`, ({ request, params }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    if (!isWorkspaceMember(db, params.id as string, id)) return notFound()
    return HttpResponse.json(
      db.workspaceMembers.filter((m) => m.workspace_id === params.id).map((m) => withUser(m, db)),
    )
  }),

  // --- Projects ---
  http.get(`${API}/workspaces/:id/projects`, ({ request, params }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    if (!isWorkspaceMember(db, params.id as string, id)) return notFound()
    return HttpResponse.json(
      db.projects.filter(
        (p) => p.workspace_id === params.id && projectAccess(db, p.id, id) !== null,
      ),
    )
  }),

  http.post(`${API}/workspaces/:id/projects`, async ({ request, params }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    const role = isWorkspaceMember(db, params.id as string, id)?.role
    if (!role) return notFound()
    if (role === 'member') return error(403, 'forbidden', 'Only owners and admins create projects')
    const body = (await request.json()) as { name: string; description?: string }
    if (!body.name?.trim()) return error(400, 'validation_error', 'Name required', 'name')
    const project = {
      id: newId(),
      workspace_id: params.id as string,
      name: body.name.trim(),
      description: body.description?.trim() || null,
    }
    db.projects.push(project)
    db.projectMembers.push({ project_id: project.id, user_id: id, role: 'manager' })
    saveDb(db)
    return HttpResponse.json(project, { status: 201 })
  }),

  http.get(`${API}/projects/:id`, ({ request, params }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    const access = projectAccess(db, params.id as string, id)
    return access ? HttpResponse.json(access.project) : notFound()
  }),

  http.get(`${API}/projects/:id/members`, ({ request, params }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    if (!projectAccess(db, params.id as string, id)) return notFound()
    return HttpResponse.json(
      db.projectMembers.filter((m) => m.project_id === params.id).map((m) => withUser(m, db)),
    )
  }),

  http.post(`${API}/projects/:id/members`, async ({ request, params }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    const access = projectAccess(db, params.id as string, id)
    if (!access) return notFound()
    if (!access.canManage) return error(403, 'forbidden', 'Only managers add members')
    const body = (await request.json()) as { user_id: string; role: 'member' }
    if (!isWorkspaceMember(db, access.project.workspace_id, body.user_id))
      return error(400, 'validation_error', 'User is not in this workspace', 'user_id')
    if (db.projectMembers.some((m) => m.project_id === params.id && m.user_id === body.user_id))
      return error(409, 'conflict', 'Already a project member', 'user_id')
    const member = { project_id: params.id as string, user_id: body.user_id, role: body.role }
    db.projectMembers.push(member)
    saveDb(db)
    return HttpResponse.json(withUser(member, db), { status: 201 })
  }),

  http.delete(`${API}/projects/:id/members/:userId`, ({ request, params }) => {
    const db = loadDb()
    const id = currentUserId(request, db)
    if (!id) return unauthorized()
    const access = projectAccess(db, params.id as string, id)
    if (!access) return notFound()
    if (!access.canManage) return error(403, 'forbidden', 'Only managers remove members')
    db.projectMembers = db.projectMembers.filter(
      (m) => !(m.project_id === params.id && m.user_id === params.userId),
    )
    saveDb(db)
    return new HttpResponse(null, { status: 204 })
  }),
]

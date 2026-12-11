import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useParams } from 'react-router-dom'
import {
  addProjectMember,
  getProject,
  listProjectMembers,
  listWorkspaceMembers,
  listWorkspaces,
  removeProjectMember,
} from '../api/endpoints'
import type { ProjectRole } from '../api/types'
import { useMe } from '../auth/session'
import { errorText } from '../i18n/errors'
import { ErrorState, Loading } from '../components/States'

// Project members matter for the AI: assignees ("для Данияра") are matched only against this list.
export function MembersPage() {
  const { t } = useTranslation()
  const { projectId = '' } = useParams()
  const queryClient = useQueryClient()
  const me = useMe()

  const project = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => getProject(projectId),
  })
  const members = useQuery({
    queryKey: ['projectMembers', projectId],
    queryFn: () => listProjectMembers(projectId),
  })
  const workspaceId = project.data?.workspace_id
  const workspaces = useQuery({ queryKey: ['workspaces'], queryFn: listWorkspaces })
  const workspaceMembers = useQuery({
    queryKey: ['workspaceMembers', workspaceId],
    queryFn: () => listWorkspaceMembers(workspaceId!),
    enabled: !!workspaceId,
  })

  const refresh = () => queryClient.invalidateQueries({ queryKey: ['projectMembers', projectId] })
  const add = useMutation({
    mutationFn: (v: { userId: string; role: ProjectRole }) =>
      addProjectMember(projectId, v.userId, v.role),
    onSuccess: refresh,
  })
  const remove = useMutation({
    mutationFn: (userId: string) => removeProjectMember(projectId, userId),
    onSuccess: refresh,
  })

  if (project.isPending || members.isPending) return <Loading />
  if (project.isError) return <ErrorState error={project.error} />
  if (members.isError)
    return <ErrorState error={members.error} onRetry={() => void members.refetch()} />

  // Managers, and owners/admins of the workspace, can change the member list (BE-06 roles).
  const wsRole = workspaces.data?.find((w) => w.id === workspaceId)?.role
  const myRole = members.data.find((m) => m.user_id === me.data?.id)?.role
  const canManage = wsRole === 'owner' || wsRole === 'admin' || myRole === 'manager'

  const inProject = new Set(members.data.map((m) => m.user_id))
  const candidates = (workspaceMembers.data ?? []).filter((m) => !inProject.has(m.user_id))
  const mutationError = add.error ?? remove.error

  return (
    <section>
      <p className="small">
        <Link to="/projects">← {t('projects.title')}</Link>
      </p>
      <h1>
        {t('members.title')}: {project.data.name}
      </h1>
      <p className="muted">{t('members.hint')}</p>

      {mutationError && (
        <p className="form-error" role="alert">
          {errorText(mutationError, t)}
        </p>
      )}

      <table className="table">
        <thead>
          <tr>
            <th>{t('members.name')}</th>
            <th>{t('auth.email')}</th>
            <th>{t('members.role')}</th>
            {canManage && <th />}
          </tr>
        </thead>
        <tbody>
          {members.data.map((m) => (
            <tr key={m.user_id}>
              <td>{m.full_name}</td>
              <td className="muted">{m.email}</td>
              <td>{t(`roles.${m.role}`)}</td>
              {canManage && (
                <td>
                  {m.user_id !== me.data?.id && (
                    <button
                      className="btn-link"
                      disabled={remove.isPending}
                      onClick={() => {
                        if (window.confirm(t('members.removeConfirm', { name: m.full_name })))
                          remove.mutate(m.user_id)
                      }}
                    >
                      {t('members.remove')}
                    </button>
                  )}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>

      {canManage && (
        <AddMember
          candidates={candidates}
          pending={add.isPending}
          onAdd={(userId, role) => add.mutate({ userId, role })}
        />
      )}
    </section>
  )
}

function AddMember({
  candidates,
  pending,
  onAdd,
}: {
  candidates: { user_id: string; full_name: string; email: string }[]
  pending: boolean
  onAdd: (userId: string, role: ProjectRole) => void
}) {
  const { t } = useTranslation()
  const [userId, setUserId] = useState('')
  const [role, setRole] = useState<ProjectRole>('member')

  if (candidates.length === 0) return <p className="muted panel">{t('members.noneToAdd')}</p>

  return (
    <form
      className="panel row"
      onSubmit={(e) => {
        e.preventDefault()
        if (userId) {
          onAdd(userId, role)
          setUserId('')
        }
      }}
    >
      <label className="field">
        <span>{t('members.person')}</span>
        <select value={userId} onChange={(e) => setUserId(e.target.value)} required>
          <option value="">{t('members.choose')}</option>
          {candidates.map((c) => (
            <option key={c.user_id} value={c.user_id}>
              {c.full_name} ({c.email})
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        <span>{t('members.role')}</span>
        <select value={role} onChange={(e) => setRole(e.target.value as ProjectRole)}>
          {(['manager', 'member', 'viewer'] as const).map((r) => (
            <option key={r} value={r}>
              {t(`roles.${r}`)}
            </option>
          ))}
        </select>
      </label>
      <button className="btn" disabled={pending || !userId}>
        {t('members.add')}
      </button>
    </form>
  )
}

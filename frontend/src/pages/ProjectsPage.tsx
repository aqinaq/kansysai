import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { createProject, createWorkspace, listProjects, listWorkspaces } from '../api/endpoints'
import type { Workspace } from '../api/types'
import { Field } from '../components/Form'
import { errorText } from '../i18n/errors'
import { Empty, ErrorState, Loading } from '../components/States'

const WORKSPACE_KEY = 'kansysai-workspace' // last chosen workspace, remembered between visits

export function ProjectsPage() {
  const { t } = useTranslation()
  const workspaces = useQuery({ queryKey: ['workspaces'], queryFn: listWorkspaces })
  const [chosenId, setChosenId] = useState(() => localStorage.getItem(WORKSPACE_KEY))

  if (workspaces.isPending) return <Loading />
  if (workspaces.isError)
    return <ErrorState error={workspaces.error} onRetry={() => void workspaces.refetch()} />

  // A new user has no workspace yet: creating one is the first step.
  if (workspaces.data.length === 0) return <CreateWorkspace />

  // The saved workspace may have been removed; fall back to the first one.
  const workspace = workspaces.data.find((w) => w.id === chosenId) ?? workspaces.data[0]
  const choose = (id: string) => {
    localStorage.setItem(WORKSPACE_KEY, id)
    setChosenId(id)
  }

  return (
    <section>
      <div className="page-head">
        <h1>{t('projects.title')}</h1>
        {workspaces.data.length > 1 && (
          <label className="inline">
            <span className="muted">{t('workspace.label')}</span>
            <select value={workspace.id} onChange={(e) => choose(e.target.value)}>
              {workspaces.data.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <ProjectList workspace={workspace} />
    </section>
  )
}

function ProjectList({ workspace }: { workspace: Workspace }) {
  const { t } = useTranslation()
  const projects = useQuery({
    queryKey: ['projects', workspace.id],
    queryFn: () => listProjects(workspace.id),
  })
  // BE-06 roles: only workspace owners and admins create projects.
  const canCreate = workspace.role === 'owner' || workspace.role === 'admin'

  if (projects.isPending) return <Loading />
  if (projects.isError)
    return <ErrorState error={projects.error} onRetry={() => void projects.refetch()} />

  return (
    <>
      {projects.data.length === 0 ? (
        <Empty>{canCreate ? t('projects.empty') : t('projects.emptyMember')}</Empty>
      ) : (
        <ul className="grid">
          {projects.data.map((p) => (
            <li key={p.id} className="tile">
              <Link to={`/projects/${p.id}/board`} className="tile-title">
                {p.name}
              </Link>
              {p.description && <p className="muted small">{p.description}</p>}
              <Link to={`/projects/${p.id}/members`} className="small">
                {t('members.title')}
              </Link>
            </li>
          ))}
        </ul>
      )}
      {canCreate && <CreateProject workspaceId={workspace.id} />}
    </>
  )
}

function CreateProject({ workspaceId }: { workspaceId: string }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const mutation = useMutation({
    mutationFn: () => createProject(workspaceId, { name, description }),
    onSuccess: () => {
      setName('')
      setDescription('')
      void queryClient.invalidateQueries({ queryKey: ['projects', workspaceId] })
    },
  })

  return (
    <form
      className="panel"
      onSubmit={(e) => {
        e.preventDefault()
        if (name.trim()) mutation.mutate()
      }}
    >
      <h2>{t('projects.create')}</h2>
      <Field
        label={t('projects.name')}
        required
        maxLength={120}
        value={name}
        onChange={(e) => setName(e.target.value)}
      />
      <Field
        label={t('projects.description')}
        value={description}
        onChange={(e) => setDescription(e.target.value)}
      />
      {mutation.isError && (
        <p className="form-error" role="alert">
          {errorText(mutation.error, t)}
        </p>
      )}
      <button className="btn" disabled={mutation.isPending || !name.trim()}>
        {t('projects.createButton')}
      </button>
    </form>
  )
}

function CreateWorkspace() {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const mutation = useMutation({
    mutationFn: () => createWorkspace(name),
    onSuccess: (ws) => {
      localStorage.setItem(WORKSPACE_KEY, ws.id)
      void queryClient.invalidateQueries({ queryKey: ['workspaces'] })
    },
  })

  return (
    <section>
      <h1>{t('workspace.welcome')}</h1>
      <p className="muted">{t('workspace.intro')}</p>
      <form
        className="panel"
        onSubmit={(e) => {
          e.preventDefault()
          if (name.trim()) mutation.mutate()
        }}
      >
        <Field
          label={t('workspace.name')}
          required
          maxLength={120}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        {mutation.isError && (
          <p className="form-error" role="alert">
            {errorText(mutation.error, t)}
          </p>
        )}
        <button className="btn" disabled={mutation.isPending || !name.trim()}>
          {t('workspace.create')}
        </button>
      </form>
    </section>
  )
}

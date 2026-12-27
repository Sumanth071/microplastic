import React, { useEffect, useState } from 'react'
import { Plus, Pencil, Trash2, Building2, Users as UsersIcon } from 'lucide-react'
import { api, getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { Badge, Button, Card, ConfirmDeleteModal, InputField, Modal, PageHeader, SelectField } from '../components/ui'

export function UsersPage() {
  const { hasPermission } = useAuth()
  const { notify } = useToast()
  const canWriteUsers = hasPermission('users:write')
  const canDeleteUsers = hasPermission('users:delete')
  const canManageLabs = hasPermission('labs:write')

  const [tab, setTab] = useState<'users' | 'labs'>('users')
  const [users, setUsers] = useState<any[]>([])
  const [labs, setLabs] = useState<any[]>([])
  const [roles, setRoles] = useState<any[]>([])

  const [userModal, setUserModal] = useState(false)
  const [editingUser, setEditingUser] = useState<any>(null)
  const [deletingUser, setDeletingUser] = useState<any>(null)
  const [userForm, setUserForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role_name: 'RESEARCHER',
    laboratory_id: '',
    department: '',
    is_active: true,
  })

  const [labModal, setLabModal] = useState(false)
  const [labForm, setLabForm] = useState({ name: '', code: '', institution: '', location: '', contact_email: '' })

  const load = async () => {
    const [uRes, lRes, rRes] = await Promise.all([
      api.get('/users', { params: { page_size: 100 } }),
      api.get('/laboratories'),
      api.get('/roles'),
    ])
    setUsers(uRes.data.items || [])
    setLabs(lRes.data.items || [])
    setRoles(rRes.data || [])
  }

  useEffect(() => {
    load()
  }, [])

  const openCreateUser = () => {
    setEditingUser(null)
    setUserForm({ full_name: '', email: '', password: '', role_name: 'RESEARCHER', laboratory_id: labs[0]?.id ? String(labs[0].id) : '', department: '', is_active: true })
    setUserModal(true)
  }

  const openEditUser = (u: any) => {
    setEditingUser(u)
    setUserForm({
      full_name: u.full_name,
      email: u.email,
      password: '',
      role_name: u.role,
      laboratory_id: u.laboratory_id ? String(u.laboratory_id) : '',
      department: u.department || '',
      is_active: u.is_active,
    })
    setUserModal(true)
  }

  const saveUser = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const payload: any = {
        full_name: userForm.full_name,
        role_name: userForm.role_name,
        laboratory_id: userForm.laboratory_id ? Number(userForm.laboratory_id) : null,
        department: userForm.department,
        is_active: userForm.is_active,
      }
      if (editingUser) {
        if (userForm.password) payload.password = userForm.password
        await api.put(`/users/${editingUser.id}`, payload)
        notify('success', 'User updated.')
      } else {
        await api.post('/users', { ...payload, email: userForm.email, password: userForm.password })
        notify('success', 'User created.')
      }
      setUserModal(false)
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const deleteUser = async () => {
    if (!deletingUser) return
    try {
      await api.delete(`/users/${deletingUser.id}`)
      notify('success', 'User deleted.')
      setDeletingUser(null)
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  const saveLab = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.post('/laboratories', labForm)
      notify('success', 'Laboratory created.')
      setLabModal(false)
      setLabForm({ name: '', code: '', institution: '', location: '', contact_email: '' })
      load()
    } catch (err) {
      notify('error', getErrorMessage(err))
    }
  }

  return (
    <div>
      <PageHeader
        title="User & Laboratory Management"
        subtitle="Role-Based Access Control across five laboratory roles and isolated research units."
        actions={
          tab === 'users' && canWriteUsers ? (
            <Button variant="teal" onClick={openCreateUser}><Plus className="w-4 h-4" /> New User</Button>
          ) : tab === 'labs' && canManageLabs ? (
            <Button variant="teal" onClick={() => setLabModal(true)}><Plus className="w-4 h-4" /> New Laboratory</Button>
          ) : undefined
        }
      />

      <div className="flex gap-2 mb-4">
        <button onClick={() => setTab('users')} className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold border ${tab === 'users' ? 'bg-navy-900 text-white border-navy-900' : 'bg-white text-slate-600'}`}>
          <UsersIcon className="w-3.5 h-3.5" /> Users ({users.length})
        </button>
        <button onClick={() => setTab('labs')} className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold border ${tab === 'labs' ? 'bg-navy-900 text-white border-navy-900' : 'bg-white text-slate-600'}`}>
          <Building2 className="w-3.5 h-3.5" /> Laboratories ({labs.length})
        </button>
      </div>

      {tab === 'users' ? (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b">
                <tr>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Laboratory</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="px-4 py-3 font-semibold text-navy-900">{u.full_name}</td>
                    <td className="px-4 py-3 text-xs text-slate-600">{u.email}</td>
                    <td className="px-4 py-3"><Badge tone="teal">{u.role_display_name}</Badge></td>
                    <td className="px-4 py-3 text-xs text-slate-600">{u.laboratory_name || 'Global'}</td>
                    <td className="px-4 py-3"><Badge tone={u.is_active ? 'emerald' : 'rose'}>{u.is_active ? 'ACTIVE' : 'INACTIVE'}</Badge></td>
                    <td className="px-4 py-3 text-right space-x-1">
                      {canWriteUsers && <button onClick={() => openEditUser(u)} className="p-1.5 rounded hover:bg-teal-50 text-teal-700"><Pencil className="w-4 h-4" /></button>}
                      {canDeleteUsers && <button onClick={() => setDeletingUser(u)} className="p-1.5 rounded hover:bg-rose-50 text-rose-600"><Trash2 className="w-4 h-4" /></button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {labs.map((l) => (
            <Card key={l.id} className="p-5">
              <div className="flex justify-between items-start">
                <div>
                  <span className="font-mono text-xs bg-slate-100 px-2 py-0.5 rounded">{l.code}</span>
                  <h3 className="text-base font-bold text-navy-900 mt-1.5">{l.name}</h3>
                  <p className="text-xs text-slate-500">{l.institution} • {l.location}</p>
                </div>
                <Badge tone="emerald">ACTIVE</Badge>
              </div>
              <p className="text-xs text-slate-600 mt-3">{l.description || l.contact_email}</p>
            </Card>
          ))}
        </div>
      )}

      <Modal open={userModal} title={editingUser ? 'Edit User' : 'Create User'} onClose={() => setUserModal(false)}>
        <form onSubmit={saveUser} className="space-y-3">
          <InputField label="Full Name" required value={userForm.full_name} onChange={(e) => setUserForm({ ...userForm, full_name: e.target.value })} />
          {!editingUser && <InputField label="Email" type="email" required value={userForm.email} onChange={(e) => setUserForm({ ...userForm, email: e.target.value })} />}
          <InputField label={editingUser ? 'New Password (leave blank to keep)' : 'Password'} type="password" required={!editingUser} value={userForm.password} onChange={(e) => setUserForm({ ...userForm, password: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <SelectField label="Role" value={userForm.role_name} onChange={(e) => setUserForm({ ...userForm, role_name: e.target.value })}>
              {roles.map((r) => <option key={r.name} value={r.name}>{r.display_name}</option>)}
            </SelectField>
            <SelectField label="Laboratory" value={userForm.laboratory_id} onChange={(e) => setUserForm({ ...userForm, laboratory_id: e.target.value })}>
              {labs.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
            </SelectField>
          </div>
          <label className="flex items-center gap-2 text-xs font-semibold text-slate-700 pt-1">
            <input type="checkbox" checked={userForm.is_active} onChange={(e) => setUserForm({ ...userForm, is_active: e.target.checked })} />
            Account Active
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" type="button" onClick={() => setUserModal(false)}>Cancel</Button>
            <Button variant="teal" type="submit">Save User</Button>
          </div>
        </form>
      </Modal>

      <Modal open={labModal} title="Create Laboratory" onClose={() => setLabModal(false)}>
        <form onSubmit={saveLab} className="space-y-3">
          <InputField label="Laboratory Name" required value={labForm.name} onChange={(e) => setLabForm({ ...labForm, name: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <InputField label="Code" required value={labForm.code} onChange={(e) => setLabForm({ ...labForm, code: e.target.value })} />
            <InputField label="Contact Email" type="email" value={labForm.contact_email} onChange={(e) => setLabForm({ ...labForm, contact_email: e.target.value })} />
          </div>
          <InputField label="Institution" value={labForm.institution} onChange={(e) => setLabForm({ ...labForm, institution: e.target.value })} />
          <InputField label="Location" value={labForm.location} onChange={(e) => setLabForm({ ...labForm, location: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" type="button" onClick={() => setLabModal(false)}>Cancel</Button>
            <Button variant="teal" type="submit">Save Laboratory</Button>
          </div>
        </form>
      </Modal>

      <ConfirmDeleteModal open={Boolean(deletingUser)} itemLabel={deletingUser?.full_name || ''} onCancel={() => setDeletingUser(null)} onConfirm={deleteUser} />
    </div>
  )
}

import { useState, useEffect } from 'react'
import {
  FileDown, CheckCircle, Loader2, Database, Search,
  LayoutDashboard, ClipboardList, Users as UsersIcon, Settings as SettingsIcon,
  ChevronRight, ArrowLeft, RefreshCw, ExternalLink, Sun, Moon, Eye
} from 'lucide-react'

const API_BASE = 'http://localhost:8000'

function App() {
  const [currentView, setCurrentView] = useState('dashboard')
  const [theme, setTheme] = useState('light')
  const [forms, setForms] = useState([])
  const [users, setUsers] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(null)
  const [notification, setNotification] = useState(null)
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedForm, setSelectedForm] = useState(null)
  const [formData, setFormData] = useState([])
  const [formExports, setFormExports] = useState([])
  const [selectedExportId, setSelectedExportId] = useState('')

  useEffect(() => {
    fetchInitialData()
    // Set theme on body
    document.documentElement.setAttribute('data-theme', theme)
  }, [theme])

  const fetchInitialData = async () => {
    setLoading(true)
    try {
      const [formsRes, usersRes, statsRes] = await Promise.all([
        fetch(`${API_BASE}/forms`).then(res => res.json()),
        fetch(`${API_BASE}/users`).then(res => res.json()),
        fetch(`${API_BASE}/stats`).then(res => res.json())
      ])
      setForms(formsRes)
      setUsers(usersRes)
      setStats(statsRes)
    } catch (err) {
      console.error("Failed to fetch initial data", err)
    } finally {
      setLoading(false)
    }
  }

  const fetchFormData = async (formId) => {
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE}/forms/${formId}/data`)
      if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`)
      const data = await res.json()
      console.log("Form data received:", data)
      setFormData(Array.isArray(data) ? data : [])
    } catch (err) {
      console.error("Failed to fetch form data", err)
      setFormData([])
    } finally {
      setLoading(false)
    }
  }

  const fetchFormExports = async (formId) => {
    try {
      const exports = await fetch(`${API_BASE}/forms/${formId}/exports`).then(res => res.json())
      setFormExports(exports)
      // Auto-select standard or first one
      if (exports.length > 0) {
        setSelectedExportId(exports[0].id)
      } else {
        setSelectedExportId('standard_pdf')
      }
    } catch (err) {
      console.error("Failed to fetch exports", err)
      setSelectedExportId('standard_pdf')
    }
  }

  const triggerExport = (formId, dataId = null) => {
    const exportKey = dataId ? `${formId}-${dataId}` : formId
    setExporting(exportKey)

    fetch(`${API_BASE}/export`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        form_id: formId,
        data_id: dataId,
        export_id: selectedExportId
      })
    })
      .then(res => res.json())
      .then(data => {
        setNotification(data.message || `Export démarré`)
        setTimeout(() => setNotification(null), 5000)
        setExporting(null)
      })
      .catch(err => {
        console.error("Export failed", err)
        setExporting(null)
      })
  }

  const showFormData = (form) => {
    setSelectedForm(form)
    setFormData([])
    setFormExports([])
    fetchFormData(form.id)
    fetchFormExports(form.id)
    setCurrentView('form-data')
  }

  const toggleTheme = () => {
    setTheme(theme === 'dark' ? 'light' : 'dark')
  }

  const filteredForms = forms.filter(f =>
    f.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    f.id.toLowerCase().includes(searchTerm.toLowerCase())
  )

  const renderSidebar = () => (
    <div className="sidebar">
      <div className="sidebar-logo">
        <Database size={24} color="#3b82f6" />
        Kizeo
      </div>
      <div className="nav-group">
        <div
          className={`nav-item ${currentView === 'dashboard' ? 'active' : ''}`}
          onClick={() => setCurrentView('dashboard')}
        >
          <LayoutDashboard size={20} /> Dashboard
        </div>
        <div
          className={`nav-item ${currentView === 'forms' || currentView === 'form-data' ? 'active' : ''}`}
          onClick={() => setCurrentView('forms')}
        >
          <ClipboardList size={20} /> Formulaires
        </div>
        <div
          className={`nav-item ${currentView === 'users' ? 'active' : ''}`}
          onClick={() => setCurrentView('users')}
        >
          <UsersIcon size={20} /> Utilisateurs
        </div>
      </div>

      <div className="theme-toggle">
        <div className="nav-item" onClick={toggleTheme}>
          {theme === 'light' ? <Sun size={20} /> : <Moon size={20} />}
          Mode {theme === 'light' ? 'Clair' : 'Sombre'}
        </div>
      </div>

      <div
        className={`nav-item ${currentView === 'settings' ? 'active' : ''}`}
        onClick={() => setCurrentView('settings')}
      >
        <SettingsIcon size={20} /> Paramètres
      </div>
    </div>
  )

  const renderDashboard = () => (
    <>
      <div className="view-header">
        <div className="view-title">
          <h1>Tableau de bord</h1>
          <p>Vue d'ensemble de votre compte Kizeo</p>
        </div>
        <button className="secondary" onClick={fetchInitialData}>
          <RefreshCw size={18} /> Actualiser
        </button>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon"><ClipboardList /></div>
          <div className="stat-info">
            <h4>Formulaires</h4>
            <div className="value">{stats?.forms_count || 0}</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon"><UsersIcon /></div>
          <div className="stat-info">
            <h4>Utilisateurs</h4>
            <div className="value">{stats?.users_count || 0}</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon"><CheckCircle /></div>
          <div className="stat-info">
            <h4>Formes Actives</h4>
            <div className="value">{stats?.active_forms || 0}</div>
          </div>
        </div>
      </div>

      <h2 style={{ marginBottom: '1.5rem' }}>Derniers formulaires</h2>
      <div className="items-grid">
        {forms.slice(0, 3).map(f => (
          <div key={f.id} className="card">
            <div className="card-header">
              <div className="card-title">
                <h3>{f.name}</h3>
                <p>ID: {f.id}</p>
              </div>
              <span className={`status-badge active`}>Actif</span>
            </div>
            <button className="secondary" onClick={() => showFormData(f)}>
              Gérer les données <ChevronRight size={16} />
            </button>
          </div>
        ))}
      </div>
    </>
  )

  const renderForms = () => (
    <>
      <div className="view-header">
        <div className="view-title">
          <h1>Formulaires</h1>
          <p>Gérez vos formulaires et lancez des exports</p>
        </div>
        <div className="search-container">
          <Search className="search-icon" size={18} />
          <input
            className="search-input"
            placeholder="Rechercher par nom ou ID..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
      </div>

      <div className="items-grid">
        {filteredForms.map(f => (
          <div key={f.id} className="card">
            <div className="card-header">
              <div className="card-title">
                <h3>{f.name}</h3>
                <p>ID: {f.id}</p>
              </div>
              <span className={`status-badge active`}>Actif</span>
            </div>
            <div style={{ display: 'flex', gap: '0.75rem' }}>
              <button style={{ flex: 1 }} onClick={() => showFormData(f)}>
                <Eye size={16} /> Voir données
              </button>
              <button
                className="secondary"
                onClick={() => triggerExport(f.id)}
                disabled={exporting === f.id}
              >
                {exporting === f.id ? <Loader2 className="animate-spin" /> : <FileDown size={16} />}
                Export
              </button>
            </div>
          </div>
        ))}
      </div>
    </>
  )

  const renderFormData = () => (
    <>
      <div className="view-header">
        <div className="view-title">
          <button className="secondary" onClick={() => setCurrentView('forms')} style={{ marginBottom: '1rem', padding: '0.4rem 0.8rem' }}>
            <ArrowLeft size={16} /> Retour
          </button>
          <h1>Saisies : {selectedForm?.name}</h1>
          <p>Données brutes récupérées depuis l'API</p>
        </div>
        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <div className="template-selector" style={{ background: 'var(--accent-soft)', padding: '0.4rem 0.8rem', borderRadius: '8px', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--accent)' }}>Matrice :</span>
            <select
              value={selectedExportId}
              onChange={(e) => setSelectedExportId(e.target.value)}
              style={{ background: 'transparent', border: 'none', color: 'var(--text)', fontSize: '0.85rem', outline: 'none', cursor: 'pointer' }}
            >
              <option value="standard_pdf">PDF Standard</option>
              {formExports.map(exp => (
                <option key={exp.id} value={exp.id}>{exp.name} ({exp.type})</option>
              ))}
            </select>
          </div>
          <button onClick={() => triggerExport(selectedForm.id)} disabled={exporting === selectedForm.id}>
            {exporting === selectedForm.id ? <Loader2 className="animate-spin" /> : <RefreshCw size={18} />}
            Exporter les 10 dernières
          </button>
        </div>
      </div>

      <div className="data-table-container">
        <table>
          <thead>
            <tr>
              <th>ID Saisie</th>
              <th>Date / Heure</th>
              <th>Utilisateur</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {formData.map(d => {
              const dataId = d.id || d._id || d.record_number;
              const dateVal = d.create_time || d.answer_time || d.update_time || d._update_time || d._create_time;
              const userName = d.user_name || d._user_name || (d.user_id ? `Utilisateur ${d.user_id}` : 'Inconnu');
              const readStatus = d.read_status || d._read_status || 'N/A';
              const isEntryExporting = exporting === `${selectedForm.id}-${dataId}`;

              return (
                <tr key={dataId || Math.random()}>
                  <td style={{ fontFamily: 'monospace', fontWeight: 600 }}>{dataId}</td>
                  <td>{dateVal ? new Date(dateVal).toLocaleString() : 'N/A'}</td>
                  <td>{userName}</td>
                  <td>
                    <span style={{ fontSize: '0.8rem', opacity: 0.7 }}>
                      {readStatus === 'read' ? 'Consulté' : readStatus === 'unread' ? 'Nouveau' : readStatus}
                    </span>
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                      <button
                        className="secondary"
                        style={{ padding: '0.5rem' }}
                        onClick={() => triggerExport(selectedForm.id, dataId)}
                        disabled={isEntryExporting || exporting === selectedForm.id}
                        title="Envoyer vers Dropbox"
                      >
                        {isEntryExporting ? <Loader2 size={14} className="animate-spin" /> : <FileDown size={14} />}
                      </button>
                      <button className="secondary" style={{ padding: '0.5rem' }} title="Voir détails">
                        <ExternalLink size={14} />
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
            {formData.length === 0 && !loading && (
              <tr>
                <td colSpan="5" style={{ padding: '4rem', textAlign: 'center', opacity: 0.5 }}>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem' }}>
                    <Database size={48} />
                    Aucune donnée trouvée pour ce formulaire.
                  </div>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  )

  const renderUsers = () => (
    <>
      <div className="view-header">
        <div className="view-title">
          <h1>Utilisateurs</h1>
          <p>Équipe accédant aux formulaires Kizeo</p>
        </div>
      </div>
      <div className="items-grid">
        {users.map(u => (
          <div key={u.id} className="card" style={{ flexDirection: 'row', alignItems: 'center', gap: '1.25rem' }}>
            <div className="stat-icon" style={{ background: 'var(--accent)', color: 'white' }}>
              <UsersIcon size={20} />
            </div>
            <div className="item-info">
              <h3>{u.first_name} {u.last_name}</h3>
              <p>{u.email}</p>
              <p style={{ marginTop: '0.25rem', opacity: 0.6, fontSize: '0.75rem' }}>Rôle: {u.role}</p>
            </div>
          </div>
        ))}
      </div>
    </>
  )

  const renderSettings = () => (
    <>
      <div className="view-header">
        <div className="view-title">
          <h1>Paramètres</h1>
          <p>Configuration de votre pipeline</p>
        </div>
      </div>
      <div className="card" style={{ maxWidth: '600px' }}>
        <h3>Connecteurs</h3>
        <p style={{ color: 'var(--text-dim)', fontSize: '0.9rem', marginBottom: '1.5rem' }}>Les secrets sont gérés via le fichier .env</p>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.9rem', fontWeight: 600 }}>API Kizeo</label>
            <div style={{ background: 'var(--accent-soft)', padding: '0.75rem', borderRadius: '8px', fontSize: '0.85rem', color: 'var(--accent)' }}>
              Connecté (Token valide)
            </div>
          </div>
          <div>
            <label style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.9rem', fontWeight: 600 }}>Dropbox</label>
            <div style={{ background: 'var(--accent-soft)', padding: '0.75rem', borderRadius: '8px', fontSize: '0.85rem', color: 'var(--accent)' }}>
              Folder: /Dossier-test-qrcode
            </div>
          </div>
          <button style={{ marginTop: '1rem' }} disabled>Édition verrouillée</button>
        </div>
      </div>
    </>
  )

  return (
    <div className="app-layout">
      {renderSidebar()}

      <main className="main-content">
        {loading ? (
          <div className="loader-container">
            <Loader2 className="animate-spin" size={48} color="var(--accent)" />
            <p>Syncronisation avec Kizeo...</p>
          </div>
        ) : (
          <>
            {currentView === 'dashboard' && renderDashboard()}
            {currentView === 'forms' && renderForms()}
            {currentView === 'form-data' && renderFormData()}
            {currentView === 'users' && renderUsers()}
            {currentView === 'settings' && renderSettings()}
          </>
        )}
      </main>

      {notification && (
        <div className="notification">
          <CheckCircle size={18} />
          {notification}
        </div>
      )}
    </div>
  )
}

export default App

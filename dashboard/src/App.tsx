import { useEffect, useState } from 'react'
import { Activity, BookOpen, ChartNoAxesCombined, ChevronRight, ClipboardList, FlaskConical, History, LayoutDashboard, Menu, Moon, Play, Radio, Settings2, ShieldAlert, Sun, Terminal, X } from 'lucide-react'
import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { Badge } from './components'
import { portfolioMode, useResource, type TargetHealth } from './api'
import { Overview } from './pages/Overview'
import { Explorer } from './pages/Explorer'
import { Cases, ExecutionHistory, Runner } from './pages/Execution'
import { Defects } from './pages/Defects'
import { Reports } from './pages/Reports'
import { ApiDocs, SettingsPage } from './pages/Reference'

const navigation = [
  { name: 'Workspace', links: [
    { to: '/', name: 'Overview', Icon: LayoutDashboard },
    { to: '/explorer', name: 'API Explorer', Icon: Terminal },
    { to: '/cases', name: 'Test Cases', Icon: ClipboardList },
    { to: '/runner', name: 'Test Runner', Icon: Play },
  ] },
  { name: 'Results', links: [
    { to: '/history', name: 'Execution History', Icon: History },
    { to: '/defects', name: 'Defect Tracker', Icon: ShieldAlert },
    { to: '/reports', name: 'Reports & Analytics', Icon: ChartNoAxesCombined },
  ] },
  { name: 'Configuration', links: [
    { to: '/docs', name: 'API Documentation', Icon: BookOpen },
    { to: '/settings', name: 'Settings', Icon: Settings2 },
  ] },
]

export function App() {
  const [theme, setTheme] = useState<'dark' | 'light'>(() => localStorage.getItem('apiforge-theme') === 'light' ? 'light' : 'dark')
  const [menu, setMenu] = useState(false)
  const location = useLocation()
  const health = useResource<TargetHealth>(portfolioMode ? null : '/target/health', 10_000)
  const pageName = navigation.flatMap(group => group.links).find(link => link.to === location.pathname)?.name ?? 'Overview'
  const healthy = health.data?.healthy && !health.error

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('apiforge-theme', theme)
  }, [theme])

  useEffect(() => {
    document.title = `${pageName} | APIForge`
    window.scrollTo({ top: 0 })
  }, [pageName])

  useEffect(() => {
    if (!menu) return
    function closeOnEscape(event: KeyboardEvent) { if (event.key === 'Escape') setMenu(false) }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [menu])

  return <div className={portfolioMode ? 'app-shell portfolio-header' : 'app-shell'}>
    <a className="skip-link" href="#workspace">Skip to content</a>
    {menu && <button className="menu-overlay" aria-label="Close navigation" onClick={() => setMenu(false)} />}
    <aside className={`sidebar ${menu ? 'menu-open' : ''}`}>
      <div className="sidebar-head"><NavLink to="/" end className="brand" onClick={() => setMenu(false)}><span className="brand-mark"><FlaskConical size={21} strokeWidth={2.25} /></span><span>APIForge<small>QA workspace</small></span></NavLink><button className="icon-button menu-close" onClick={() => setMenu(false)} aria-label="Close menu"><X size={19} /></button></div>
      <nav aria-label="Main navigation">{navigation.map(group => <div className="nav-group" key={group.name}><span className="nav-label">{group.name}</span>{group.links.map(({ to, name, Icon }) => <NavLink key={to} to={to} end onClick={() => setMenu(false)} className={({ isActive }) => `nav-link ${isActive ? 'nav-active' : ''}`}><Icon size={17} strokeWidth={1.8} /><span>{name}</span></NavLink>)}</div>)}</nav>
      <div className="sidebar-foot"><span className={`connection-icon ${healthy ? 'green' : 'muted'}`}><Radio size={17} /></span><div><strong>{portfolioMode ? 'Recorded portfolio' : 'Local sandbox'}</strong><small>Restful Booker Platform</small></div></div>
    </aside>
    <div className="workspace">
      <header className="topbar"><div className="breadcrumbs"><button className="icon-button menu-trigger" aria-label="Open navigation" aria-expanded={menu} onClick={() => setMenu(true)}><Menu size={20} /></button><Activity size={16} className="breadcrumb-icon" /><span>Workspace</span><ChevronRight size={13} /><strong>{pageName}</strong></div><div className="top-actions"><span className="header-health">{portfolioMode ? <Badge status="recorded" text="Read-only portfolio" /> : <Badge status={health.loading ? 'queued' : healthy ? 'healthy' : 'offline'} text={health.loading ? 'Checking target' : healthy ? 'Target online' : 'Target unavailable'} />}</span><span className="header-divider" /><button className="icon-button" aria-label={theme === 'dark' ? 'Use light theme' : 'Use dark theme'} title={theme === 'dark' ? 'Use light theme' : 'Use dark theme'} onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>{theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}</button></div></header>
      <main id="workspace" className="page">
        <Routes>
          <Route path="/" element={<Overview health={health.data} healthError={health.error} />} />
          <Route path="/explorer" element={<Explorer />} />
          <Route path="/cases" element={<Cases />} />
          <Route path="/runner" element={<Runner />} />
          <Route path="/history" element={<ExecutionHistory />} />
          <Route path="/defects" element={<Defects />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/docs" element={<ApiDocs />} />
          <Route path="/settings" element={<SettingsPage health={health.data} healthError={health.error} theme={theme} onTheme={setTheme} />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  </div>
}

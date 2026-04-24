import { ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { LayoutDashboard, FolderKanban, Database, Settings, Play, Shield } from 'lucide-react'

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/projects', label: 'Projects', icon: FolderKanban },
  { path: '/datasets', label: 'Datasets', icon: Database },
  { path: '/configs', label: 'Eval Configs', icon: Settings },
  { path: '/evaluations', label: 'Evaluations', icon: Play },
]

export default function Layout({ user, onLogout, children }: { user: { email: string; role: string }; onLogout: () => void; children: ReactNode }) {
  const location = useLocation()

  return (
    <div className="flex h-screen">
      <aside className="w-56 border-r bg-muted/40 flex flex-col">
        <div className="p-4 border-b">
          <h1 className="text-lg font-bold">IPSA-Eval</h1>
        </div>
        <nav className="flex-1 p-2 space-y-1">
          {navItems.map(item => (
            <Link key={item.path} to={item.path}
              className={`flex items-center gap-2 px-3 py-2 rounded-md text-sm ${location.pathname === item.path ? 'bg-primary text-primary-foreground' : 'hover:bg-accent'}`}>
              <item.icon className="h-4 w-4" />{item.label}
            </Link>
          ))}
          {user.role === 'platform_admin' && (
            <Link to="/admin"
              className={`flex items-center gap-2 px-3 py-2 rounded-md text-sm ${location.pathname === '/admin' ? 'bg-primary text-primary-foreground' : 'hover:bg-accent'}`}>
              <Shield className="h-4 w-4" />Admin
            </Link>
          )}
        </nav>
        <div className="p-4 border-t">
          <p className="text-xs text-muted-foreground truncate">{user.email}</p>
          <button onClick={onLogout} className="text-xs text-muted-foreground hover:text-foreground mt-1">Logout</button>
        </div>
      </aside>
      <main className="flex-1 overflow-auto p-6">{children}</main>
    </div>
  )
}

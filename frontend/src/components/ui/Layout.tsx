import React from 'react'
import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '@/context/AuthContext'
import { useTheme } from '@/context/ThemeContext'
import { LayoutDashboard, FolderOpen, LogOut, Zap, Sun, Moon } from 'lucide-react'
import clsx from 'clsx'

export default function Layout() {
  const { user, logout } = useAuth()
  const { isDark, toggleTheme } = useTheme()
  const navigate = useNavigate()

  const handleLogout = () => { logout(); navigate('/login') }

  const navItems = [
    { to: '/',         label: 'Home',     Icon: LayoutDashboard },
    { to: '/projects', label: 'Projects', Icon: FolderOpen },
  ]

  return (
    <div className="flex h-screen overflow-hidden bg-surface dark:bg-slate-950">
      {/* Sidebar */}
      <aside className="w-56 flex-shrink-0 bg-white dark:bg-slate-900 border-r border-border dark:border-slate-700/60 flex flex-col">
        {/* Logo */}
        <div className="flex items-center gap-2 px-5 py-4 border-b border-border dark:border-slate-700/60">
          <div className="w-7 h-7 bg-brand-500 rounded flex items-center justify-center shadow-sm shadow-brand-500/30">
            <Zap size={14} className="text-white" />
          </div>
          <span className="font-semibold text-sm text-gray-900 dark:text-slate-100 tracking-tight">VentureForge AI</span>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 pt-4 space-y-0.5">
          {navItems.map(({ to, label, Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-2.5 px-3 py-2 rounded-md text-sm transition-colors',
                  isActive
                    ? 'bg-brand-50 dark:bg-brand-500/15 text-brand-600 dark:text-brand-400 font-medium'
                    : 'text-muted dark:text-slate-400 hover:bg-surface dark:hover:bg-slate-800 hover:text-gray-900 dark:hover:text-slate-100'
                )
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* User footer */}
        <div className="px-3 py-4 border-t border-border dark:border-slate-700/60">
          <div className="px-3 mb-2">
            <p className="text-xs font-medium text-gray-900 dark:text-slate-100 truncate">{user?.name}</p>
            <p className="text-xs text-muted dark:text-slate-500 truncate">{user?.email}</p>
            <span className="mt-1 inline-block badge badge-blue">{user?.plan ?? 'lite'}</span>
          </div>

          {/* Theme toggle */}
          <button
            onClick={toggleTheme}
            className="flex items-center gap-2 w-full px-3 py-2 rounded-md text-sm text-muted dark:text-slate-400 hover:bg-surface dark:hover:bg-slate-800 hover:text-gray-900 dark:hover:text-slate-100 transition-colors mb-0.5"
            title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            {isDark
              ? <><Sun size={14} /><span>Light Mode</span></>
              : <><Moon size={14} /><span>Dark Mode</span></>
            }
          </button>

          <button
            onClick={handleLogout}
            className="flex items-center gap-2 w-full px-3 py-2 rounded-md text-sm text-muted dark:text-slate-400 hover:bg-surface dark:hover:bg-slate-800 hover:text-gray-900 dark:hover:text-slate-100 transition-colors"
          >
            <LogOut size={14} /> Sign out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto bg-surface dark:bg-slate-950">
        <Outlet />
      </main>
    </div>
  )
}

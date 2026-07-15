/**
 * LoginPage — IBM App ID OIDC entry point.
 * In dev (APPID_BYPASS=true), shows a one-click "Continue as Demo" button.
 */
import React from 'react'
import { useNavigate } from 'react-router-dom'
import { Zap, ArrowRight, Lock, Sparkles } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { useTheme } from '@/context/ThemeContext'
import { Sun, Moon } from 'lucide-react'

export default function LoginPage() {
  const { login } = useAuth()
  const { isDark, toggleTheme } = useTheme()
  const navigate = useNavigate()
  const isDev = import.meta.env.DEV || import.meta.env.VITE_APPID_BYPASS === 'true'

  const handleDevLogin = () => {
    login('dev-token', {
      user_id: 'dev-user-001',
      email: 'founder@ventureforge.ai',
      name: 'Demo Founder',
      plan: 'lite',
    })
    navigate('/')
  }

  const handleIBMLogin = () => {
    // Redirect to IBM App ID authorization endpoint
    const issuer = import.meta.env.VITE_APPID_ISSUER ?? ''
    const clientId = import.meta.env.VITE_APPID_CLIENT_ID ?? ''
    const redirect = encodeURIComponent(window.location.origin + '/callback')
    window.location.href = `${issuer}/authorization?response_type=code&client_id=${clientId}&redirect_uri=${redirect}&scope=openid+profile+email`
  }

  return (
    <div className="min-h-screen bg-surface dark:bg-slate-950 flex items-center justify-center px-4 transition-colors duration-200">
      {/* Theme toggle top-right */}
      <button
        onClick={toggleTheme}
        className="fixed top-4 right-4 p-2 rounded-full bg-white dark:bg-slate-800 border border-border dark:border-slate-700/60 text-muted dark:text-slate-400 hover:text-gray-900 dark:hover:text-slate-100 shadow-sm transition-colors"
        title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
      >
        {isDark ? <Sun size={16} /> : <Moon size={16} />}
      </button>

      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-border dark:border-slate-700/60 shadow-xl dark:shadow-2xl dark:shadow-black/40 p-8 w-full max-w-md animate-fade-in">
        {/* Logo */}
        <div className="flex items-center gap-3 mb-8">
          <div className="w-10 h-10 bg-brand-500 rounded-xl flex items-center justify-center shadow-md shadow-brand-500/30">
            <Zap size={20} className="text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-gray-900 dark:text-slate-100">VentureForge AI</h1>
            <p className="text-xs text-muted dark:text-slate-500">Enterprise Startup Blueprint Generator</p>
          </div>
        </div>

        {/* Feature pill */}
        <div className="flex items-center gap-1.5 mb-6 px-3 py-1.5 bg-brand-50 dark:bg-brand-500/10 border border-brand-100 dark:border-brand-500/20 rounded-full w-fit">
          <Sparkles size={12} className="text-brand-500 dark:text-brand-400" />
          <span className="text-xs font-medium text-brand-600 dark:text-brand-400">Powered by IBM Granite LLM</span>
        </div>

        <h2 className="text-base font-semibold text-gray-900 dark:text-slate-100 mb-1">Sign in to your account</h2>
        <p className="text-sm text-muted dark:text-slate-500 mb-6">
          Generate AI-powered startup blueprints with watsonx.ai
        </p>

        {/* Dev bypass */}
        {isDev && (
          <>
            <button
              id="dev-login-btn"
              onClick={handleDevLogin}
              className="btn-primary w-full flex items-center justify-center gap-2 py-3 mb-4"
            >
              Continue as Demo User
              <ArrowRight size={16} />
            </button>
            <div className="flex items-center gap-3 mb-4">
              <hr className="flex-1 border-border dark:border-slate-700/60" />
              <span className="text-xs text-muted dark:text-slate-500">or sign in with</span>
              <hr className="flex-1 border-border dark:border-slate-700/60" />
            </div>
          </>
        )}

        {/* IBM App ID button */}
        <button
          id="ibm-login-btn"
          onClick={handleIBMLogin}
          className="btn-ghost w-full flex items-center justify-center gap-2 py-3"
          disabled={isDev && !import.meta.env.VITE_APPID_ISSUER}
        >
          <Lock size={15} />
          Sign in with IBM App ID
        </button>

        <p className="text-xs text-muted dark:text-slate-600 text-center mt-6">
          IBM SkillsBuild AICTE 2026 · Problem Statement 20
        </p>
      </div>
    </div>
  )
}

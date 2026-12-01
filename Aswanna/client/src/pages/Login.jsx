import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../utils/auth.jsx';
import { Sprout } from 'lucide-react';

export default function Login({ officer = false }) {
  const { t } = useTranslation();
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await login(email, password);
      if (!officer) navigate(location.state?.from || '/tracker/records');
    } catch (err) {
      setError(err.message || 'Invalid credentials');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-page flex items-center justify-center p-4">
      <div className="bg-white rounded-card shadow-sm border border-border w-full max-w-md p-6 md:p-8">
        <div className="flex flex-col items-center mb-8">
          <div className="w-16 h-16 bg-primary rounded-full flex items-center justify-center text-emerald-400 mb-4 shadow-sm">
            <Sprout size={32} />
          </div>
          <h1 className="text-2xl font-bold text-slate-900 text-center">
            {t(officer ? 'callAvailability.officerSignIn' : 'auth.loginTitle')}
          </h1>
          <p className="text-sm text-slate-500 mt-1 text-center">
            {t(officer ? 'callAvailability.officerSignInHelp' : 'auth.loginSubtitle')}
          </p>
        </div>

        {error && (
          <div role="alert" className="mb-4 p-3 bg-rose-50 text-rose-800 border border-rose-300 rounded-control text-sm font-medium">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="aswanna-login-email" className="block text-sm font-bold text-slate-700 mb-1">
              {t('auth.emailLabel')}
            </label>
            <input
              id="aswanna-login-email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={e => setEmail(e.target.value)}
              className="w-full px-4 py-2.5 rounded-control border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-shadow"
              placeholder="sunil@aswanna.lk"
            />
          </div>
          <div>
            <label htmlFor="aswanna-login-password" className="block text-sm font-bold text-slate-700 mb-1">
              {t('auth.passwordLabel')}
            </label>
            <input
              id="aswanna-login-password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={e => setPassword(e.target.value)}
              className="w-full px-4 py-2.5 rounded-control border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-none transition-shadow"
              placeholder="••••••••"
            />
          </div>
          
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-primary hover:bg-navActive text-white font-bold py-2.5 rounded-control transition-colors mt-2 disabled:opacity-70"
          >
            {loading ? '...' : t('auth.loginButton')}
          </button>
        </form>

        {!officer && <div className="mt-6 pt-6 border-t border-border text-center text-sm">
          <span className="text-slate-500 mr-2">{t('auth.registerPrompt')}</span>
          <Link to="/register" className="text-primary font-bold hover:underline">
            {t('auth.registerLink')}
          </Link>
        </div>}
      </div>
    </div>
  );
}

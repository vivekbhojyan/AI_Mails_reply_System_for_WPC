import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { 
  Inbox, 
  FileText, 
  BookOpen, 
  Settings, 
  CheckCircle2, 
  AlertCircle,
  LogOut
} from 'lucide-react';
import { getAuthStatus, clearAuthToken, AuthStatus } from '../services/api';

export const Navbar: React.FC<{ onLogout?: () => void }> = ({ onLogout }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const [auth, setAuth] = useState<AuthStatus | null>(null);

  const handleLogout = () => {
    clearAuthToken();
    onLogout?.();
    navigate('/login', { replace: true });
  };

  useEffect(() => {
    getAuthStatus().then(setAuth).catch(() => setAuth(null));
  }, [location.pathname]);

  const navLinks = [
    { name: 'Dashboard & Inbox', path: '/dashboard', icon: Inbox },
    { name: 'Review Drafts', path: '/drafts', icon: FileText },
    { name: 'Knowledge Base', path: '/knowledge-base', icon: BookOpen },
    { name: 'Settings', path: '/settings', icon: Settings },
  ];

  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <div className="flex items-center space-x-3">
            <Link to="/dashboard" className="flex items-center">
              <img
                src="/wpc-logo.png"
                alt="White Polar Consultancy"
                className="h-9 w-auto object-contain"
              />
            </Link>
          </div>

          {/* Simple Navigation */}
          <nav className="flex items-center space-x-1">
            {navLinks.map((item) => {
              const Icon = item.icon;
              const isActive = location.pathname === item.path || (item.path !== '/dashboard' && location.pathname.startsWith(item.path));
              return (
                <Link
                  key={item.name}
                  to={item.path}
                  className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-indigo-50 text-indigo-700 font-semibold'
                      : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? 'text-indigo-600' : 'text-slate-400'}`} />
                  <span>{item.name}</span>
                </Link>
              );
            })}
          </nav>

          {/* Right Actions */}
          <div className="flex items-center space-x-2.5">
            <Link
              to="/settings"
              className={`flex items-center space-x-1.5 px-2.5 py-1 rounded-full text-xs font-medium border transition-colors ${
                auth?.is_authenticated
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-amber-50 text-amber-700 border-amber-200 hover:bg-amber-100'
              }`}
            >
              {auth?.is_authenticated ? (
                <>
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                  <span className="hidden sm:inline">{auth.email || 'Connected'}</span>
                </>
              ) : (
                <>
                  <AlertCircle className="w-3.5 h-3.5 text-amber-600" />
                  <span>Connect Google</span>
                </>
              )}
            </Link>

            <button
              type="button"
              onClick={handleLogout}
              title="Sign out"
              className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-lg text-xs font-medium text-slate-600 hover:text-rose-700 hover:bg-rose-50 border border-slate-200 transition-colors"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Logout</span>
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};

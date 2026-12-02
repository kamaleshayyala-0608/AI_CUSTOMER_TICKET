import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { AuthState, User } from '@/types';
import api, { setToken, clearAuth, getToken, getUser } from '@/services/api';

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setTokenState] = useState<string | null>(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const t = getToken();
    const u = getUser();
    if (t && u) {
      setTokenState(t);
      setUser(u);
      setIsAuthenticated(true);
    }
    setLoading(false);
  }, []);

  const login = useCallback((tok: string, usr: User) => {
    setToken(tok, usr);
    setTokenState(tok);
    setUser(usr);
    setIsAuthenticated(true);
  }, []);

  const logout = useCallback(() => {
    clearAuth();
    setTokenState(null);
    setUser(null);
    setIsAuthenticated(false);
    window.location.href = '/login';
  }, []);

  const value = { user, token, isAuthenticated, loading, login, logout };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}

import React, { createContext, useContext, useState, useEffect } from 'react';
import { setAuthToken, apiFetch, OFFICER_SESSION } from './api';
import { integrated, officerWorkspace } from '../integration.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [farmerProfile, setFarmerProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [workspaceError, setWorkspaceError] = useState(null);

  const openWorkspace = async () => {
    setLoading(true);
    setWorkspaceError(null);
    setAuthToken(null);
    try {
      const res = await apiFetch('/auth/workspace', { method: 'POST' });
      setAuthToken(res.token);
      setUser(res.user);
      setFarmerProfile(res.farmerProfile || null);
    } catch (error) {
      setWorkspaceError(error.message || 'Farm records are unavailable.');
    } finally {
      setLoading(false);
    }
  };

  // Restore session on initial load using saved token in sessionStorage or localStorage
  useEffect(() => {
    if (integrated && !officerWorkspace) { void openWorkspace(); return; }
    async function restoreSession() {
      const sessionKey = officerWorkspace ? OFFICER_SESSION : 'aswanna_session';
      const savedToken = sessionStorage.getItem(sessionKey) || (!officerWorkspace && localStorage.getItem(sessionKey));
      if (savedToken) {
        setAuthToken(savedToken);
        try {
          const res = await apiFetch('/api/auth/me');
          const userData = res?.user || res;
          if ((userData?._id || userData?.email) && (!officerWorkspace || userData.role === 'officer')) {
            setUser(userData);
            setFarmerProfile(res?.farmerProfile || null);
          } else {
            sessionStorage.removeItem(sessionKey);
            if (!officerWorkspace) localStorage.removeItem(sessionKey);
            setAuthToken(null);
          }
        } catch (err) {
          sessionStorage.removeItem(sessionKey);
          if (!officerWorkspace) localStorage.removeItem(sessionKey);
          setAuthToken(null);
        }
      }
      setLoading(false);
    }
    restoreSession();
  }, []);

  const login = async (email, password) => {
    const res = await apiFetch(officerWorkspace ? '/api/auth/officer-login' : '/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    if (res?.token) {
      setAuthToken(res.token);
      sessionStorage.setItem(officerWorkspace ? OFFICER_SESSION : 'aswanna_session', res.token);
      if (!officerWorkspace) localStorage.setItem('aswanna_session', res.token);
      setUser(res.user);
      if (officerWorkspace) return res;
      // Fetch profile
      try {
        const meRes = await apiFetch('/api/auth/me');
        if (meRes?.farmerProfile) {
          setFarmerProfile(meRes.farmerProfile);
        }
      } catch (err) {
        // ignore profile fetch failure
      }
    }
    return res;
  };

  const register = async (data) => {
    const res = await apiFetch('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    });
    if (res?.token) {
      setAuthToken(res.token);
      sessionStorage.setItem('aswanna_session', res.token);
      localStorage.setItem('aswanna_session', res.token);
      setUser(res.user);
    }
    return res;
  };

  const logout = () => {
    sessionStorage.removeItem(officerWorkspace ? OFFICER_SESSION : 'aswanna_session');
    if (!officerWorkspace) localStorage.removeItem('aswanna_session');
    setAuthToken(null);
    setUser(null);
    setFarmerProfile(null);
  };

  return (
    <AuthContext.Provider value={{ user, farmerProfile, loading, login, register, logout, workspaceError, openWorkspace }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

import React, { createContext, useContext, useState, useCallback } from 'react';
import { authApi } from '../api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser]       = useState(null);
  const [token, setToken]     = useState(() => localStorage.getItem('rs_token'));
  const [loading, setLoading] = useState(false);

  const login = useCallback(async (email, password) => {
    setLoading(true);
    try {
      const { data } = await authApi.login({ email, password });
      localStorage.setItem('rs_token', data.access_token);
      setToken(data.access_token);
      // Fetch user profile immediately after login
      const { data: me } = await authApi.me();
      setUser(me);
      return { ok: true };
    } catch (err) {
      return { ok: false, message: err.response?.data?.detail || 'Login failed.' };
    } finally {
      setLoading(false);
    }
  }, []);

  const register = useCallback(async (full_name, email, password) => {
    setLoading(true);
    try {
      await authApi.register({ full_name, email, password });
      return { ok: true };
    } catch (err) {
      return { ok: false, message: err.response?.data?.detail || 'Registration failed.' };
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('rs_token');
    setToken(null);
    setUser(null);
  }, []);

  const forgotPassword = useCallback(async (email) => {
    try {
      const { data } = await authApi.forgotPassword(email);
      return { ok: true, message: data.message };
    } catch (err) {
      return { ok: false, message: err.response?.data?.detail || 'Request failed.' };
    }
  }, []);

  const resetPassword = useCallback(async (token, newPassword) => {
    try {
      const { data } = await authApi.resetPassword(token, newPassword);
      return { ok: true, message: data.message };
    } catch (err) {
      return { ok: false, message: err.response?.data?.detail || 'Reset failed.' };
    }
  }, []);

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, forgotPassword, resetPassword }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}

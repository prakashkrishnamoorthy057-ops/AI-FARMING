import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import api from '../services/api';
import type { FarmDetails, User, UserRole } from '../types';

interface AuthContextType {
  user: User | null;
  farm: FarmDetails | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    name: string;
    email: string;
    password: string;
    role: UserRole;
    phone?: string;
    preferred_lang?: 'ta' | 'en';
    farm_name?: string;
    location?: string;
    district?: string;
  }) => Promise<void>;
  logout: () => void;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  farm: null,
  loading: true,
  login: async () => {},
  register: async () => {},
  logout: () => {},
  refreshProfile: async () => {},
});

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [farm, setFarm] = useState<FarmDetails | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshProfile = useCallback(async () => {
    const token = localStorage.getItem('velaan_token');
    if (!token) {
      setUser(null);
      setFarm(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get('/auth/me');
      setUser(res.data.user);
      setFarm(res.data.farm);
    } catch {
      localStorage.removeItem('velaan_token');
      setUser(null);
      setFarm(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = async (email: string, password: string) => {
    const res = await api.post('/auth/login', { email, password });
    localStorage.setItem('velaan_token', res.data.token);
    setUser(res.data.user);
    await refreshProfile();
  };

  const register = async (payload: {
    name: string;
    email: string;
    password: string;
    role: UserRole;
    phone?: string;
    preferred_lang?: 'ta' | 'en';
    farm_name?: string;
    location?: string;
    district?: string;
  }) => {
    const res = await api.post('/auth/register', payload);
    localStorage.setItem('velaan_token', res.data.token);
    setUser(res.data.user);
    await refreshProfile();
  };

  const logout = () => {
    localStorage.removeItem('velaan_token');
    setUser(null);
    setFarm(null);
  };

  return (
    <AuthContext.Provider value={{ user, farm, loading, login, register, logout, refreshProfile }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);

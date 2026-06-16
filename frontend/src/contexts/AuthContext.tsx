/**
 * Auth Context — manages authentication state application-wide.
 * Provides user session, login/logout, and token management.
 */
'use client';

import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { apiClient, tokenStorage } from '@/lib/api-client';
import type { User } from '@/types';

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();

  const refreshUser = useCallback(async () => {
    try {
      const token = tokenStorage.getToken();
      if (!token) {
        setUser(null);
        return;
      }
      const userData = await apiClient.auth.me();
      setUser(userData);
    } catch {
      setUser(null);
      tokenStorage.clearTokens();
    }
  }, []);

  useEffect(() => {
    const initializeAuth = async () => {
      await Promise.resolve();
      await refreshUser();
      setIsLoading(false);
    };
    initializeAuth();
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    await apiClient.auth.login({ email, password });
    const userData = await apiClient.auth.me();
    setUser(userData);
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiClient.auth.logout();
    } catch {
      // Ignore logout errors
    } finally {
      setUser(null);
      tokenStorage.clearTokens();
      router.push('/auth/login');
    }
  }, [router]);

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: !!user,
        login,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}

export function useRequireAuth(role?: 'candidate' | 'recruiter' | 'admin') {
  const { user, isLoading, isAuthenticated } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading) {
      if (!isAuthenticated) {
        router.push('/auth/login');
      } else if (role && user?.role !== role) {
        router.push('/unauthorized');
      }
    }
  }, [isLoading, isAuthenticated, user, role, router]);

  return { user, isLoading };
}

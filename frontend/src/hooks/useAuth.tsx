/**
 * Authentication Hook and Context
 * Manages user authentication state across the application
 */

import { createContext, useContext, useState, useEffect, useCallback, type ReactNode } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api, getAccessToken, setAccessToken, clearAccessToken, isAuthenticated, type TokenResponse, type UserOut } from '../services/api/client';

// ============================================
// Types
// ============================================

interface AuthContextType {
  user: UserOut | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, full_name?: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

interface LoginCredentials {
  email: string;
  password: string;
}

interface RegisterCredentials {
  email: string;
  password: string;
  full_name?: string;
}

// ============================================
// Context
// ============================================

const AuthContext = createContext<AuthContextType | undefined>(undefined);

// ============================================
// Provider
// ============================================

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserOut | null>(null);
  const [isInitialized, setIsInitialized] = useState(false);
  const queryClient = useQueryClient();

  // Fetch user on init if token exists
  const { data: userData, isLoading: userLoading, refetch: refetchUser } = useQuery({
    queryKey: ['auth', 'user'],
    queryFn: () => api.auth.me(),
    enabled: isAuthenticated() && isInitialized,
    retry: false,
    staleTime: Infinity,
  });

  useEffect(() => {
    if (userData) {
      setUser(userData);
    }
  }, [userData]);

  useEffect(() => {
    const initAuth = async () => {
      if (isAuthenticated()) {
        try {
          const result = await refetchUser();
          if (result.data) {
            setUser(result.data);
          } else {
            clearAccessToken();
            setUser(null);
          }
        } catch {
          // Token might be invalid, clear it
          clearAccessToken();
          setUser(null);
        }
      }
      setIsInitialized(true);
    };
    initAuth();
  }, [refetchUser]);

  const loginMutation = useMutation({
    mutationFn: (credentials: LoginCredentials) => api.auth.login(credentials),
    onSuccess: (data: TokenResponse) => {
      setAccessToken(data.access_token);
      setUser(data.user);
      queryClient.setQueryData(['auth', 'user'], data.user);
    },
  });

  const registerMutation = useMutation({
    mutationFn: (credentials: RegisterCredentials) => api.auth.register(credentials),
    onSuccess: (data: TokenResponse) => {
      setAccessToken(data.access_token);
      setUser(data.user);
      queryClient.setQueryData(['auth', 'user'], data.user);
    },
  });

  const login = useCallback(async (email: string, password: string) => {
    await loginMutation.mutateAsync({ email, password });
  }, [loginMutation]);

  const register = useCallback(async (email: string, password: string, full_name?: string) => {
    await registerMutation.mutateAsync({ email, password, full_name });
  }, [registerMutation]);

  const logout = useCallback(() => {
    clearAccessToken();
    setUser(null);
    queryClient.clear();
  }, [queryClient]);

  const refreshUser = useCallback(async () => {
    if (isAuthenticated()) {
      await refetchUser();
    }
  }, [refetchUser]);

  const value: AuthContextType = {
    user,
    isLoading: userLoading || !isInitialized,
    isAuthenticated: !!user,
    login,
    register,
    logout,
    refreshUser,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

// ============================================
// Hook
// ============================================

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

// ============================================
// Protected Route Hook
// ============================================

export function useRequireAuth(redirectTo: string = '/sign-in') {
  const { isAuthenticated, isLoading } = useAuth();
  const [shouldRedirect, setShouldRedirect] = useState(false);

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      setShouldRedirect(true);
    }
  }, [isAuthenticated, isLoading]);

  if (shouldRedirect) {
    if (typeof window !== 'undefined') {
      window.location.href = redirectTo;
    }
    return { isAuthenticated: false, isLoading: true };
  }

  return { isAuthenticated, isLoading };
}
/**
 * Session Context Hook
 * Tracks the active CareerTwin session_id and user profile defaults across feature pages.
 */

import { useState, useCallback, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api/client';
import type { ProfileOut } from '../types/api';

const SESSION_STORAGE_KEY = 'careertwin_session_id';

export function useSessionContext() {
  const [storedSessionId, setStoredSessionId] = useState<string | undefined>(() => {
    if (typeof window === 'undefined') return undefined;
    return window.localStorage.getItem(SESSION_STORAGE_KEY) || undefined;
  });

  const { data: profile, isLoading } = useQuery<ProfileOut>({
    queryKey: ['profile'],
    queryFn: () => api.profile.get(),
    staleTime: 60_000,
    retry: false,
  });

  const sessionId = storedSessionId || profile?.default_session_id || undefined;

  useEffect(() => {
    if (!storedSessionId && profile?.default_session_id && typeof window !== 'undefined') {
      window.localStorage.setItem(SESSION_STORAGE_KEY, profile.default_session_id);
    }
  }, [storedSessionId, profile?.default_session_id]);

  const setSessionId = useCallback((id: string) => {
    setStoredSessionId(id);
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(SESSION_STORAGE_KEY, id);
    }
  }, []);

  return {
    sessionId,
    setSessionId,
    profile,
    targetRole: profile?.target_role || '',
    isLoadingProfile: isLoading,
  };
}

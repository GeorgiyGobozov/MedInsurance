/** Authentication state: token in sessionStorage, profile in memory. */

import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";

import { fetchMe, login as loginRequest } from "@/api/auth";
import { getStoredToken, setStoredToken, UNAUTHORIZED_EVENT } from "@/api/client";
import { AuthContext, type AuthContextValue } from "@/auth/context";
import type { User } from "@/types";

export function AuthProvider({ children }: { children: ReactNode }): JSX.Element {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const signOut = useCallback((): void => {
    setStoredToken(null);
    setUser(null);
  }, []);

  const refresh = useCallback(async (): Promise<void> => {
    if (!getStoredToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await fetchMe();
      setUser(profile);
    } catch {
      // An expired or revoked token must not keep the session alive.
      setStoredToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const handler = (): void => setUser(null);
    window.addEventListener(UNAUTHORIZED_EVENT, handler);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, handler);
  }, []);

  const signIn = useCallback(async (email: string, password: string): Promise<User> => {
    const token = await loginRequest(email, password);
    setStoredToken(token.access_token);
    setUser(token.user);
    return token.user;
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, loading, signIn, signOut, refresh }),
    [user, loading, signIn, signOut, refresh],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

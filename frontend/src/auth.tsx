import React, { createContext, useCallback, useContext, useEffect, useState } from "react";

import { api, ApiError, TOKEN_KEY, User } from "@/src/api";
import { queryClient } from "@/src/query-client";
import { storage } from "@/src/utils/storage";

type AuthCtx = {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: { email: string; password: string; pseudo: string; statut: string }) => Promise<void>;
  logout: () => Promise<void>;
  setUser: (u: User) => void;
};

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      const token = await storage.secureGet<string | null>(TOKEN_KEY, null);
      if (token) {
        try {
          setUser(await api<User>("/auth/me"));
        } catch (e) {
          if (e instanceof ApiError && e.status === 401) await storage.secureRemove(TOKEN_KEY);
        }
      }
      setLoading(false);
    })();
  }, []);

  const handleSession = async (res: { token: string; user: User }) => {
    await storage.secureSet(TOKEN_KEY, res.token);
    queryClient.clear();
    setUser(res.user);
  };

  const login = useCallback(async (email: string, password: string) => {
    await handleSession(await api("/auth/login", { method: "POST", body: { email, password } }));
  }, []);

  const register = useCallback(async (data: { email: string; password: string; pseudo: string; statut: string }) => {
    await handleSession(await api("/auth/register", { method: "POST", body: data }));
  }, []);

  const logout = useCallback(async () => {
    await storage.secureRemove(TOKEN_KEY);
    queryClient.clear();
    setUser(null);
  }, []);

  return <Ctx.Provider value={{ user, loading, login, register, logout, setUser }}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth outside AuthProvider");
  return v;
}

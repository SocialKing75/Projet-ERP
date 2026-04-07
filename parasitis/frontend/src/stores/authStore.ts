import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { UserInfo } from "../types";
import api from "../api/client";

interface AuthState {
  token: string | null;
  user: UserInfo | null;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  checkAuth: () => Promise<boolean>;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      token: null,
      user: null,
      isAuthenticated: false,

      login: async (username: string, password: string) => {
        const response = await api.post<{ access_token: string; expires_in: number }>(
          "/api/auth/login",
          { username, password }
        );

        api.setToken(response.access_token);

        // Recuperer les infos utilisateur
        const user = await api.get<UserInfo>("/api/auth/me");

        set({
          token: response.access_token,
          user,
          isAuthenticated: true,
        });
      },

      logout: () => {
        api.setToken(null);
        set({
          token: null,
          user: null,
          isAuthenticated: false,
        });
      },

      checkAuth: async () => {
        const { token } = get();
        if (!token) return false;

        api.setToken(token);

        try {
          const user = await api.get<UserInfo>("/api/auth/me");
          set({ user, isAuthenticated: true });
          return true;
        } catch {
          // Token invalide ou expire
          set({ token: null, user: null, isAuthenticated: false });
          api.setToken(null);
          return false;
        }
      },
    }),
    {
      name: "chef-auth",
      partialize: (state) => ({ token: state.token }),
    }
  )
);

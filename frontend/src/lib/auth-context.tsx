"use client";

import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  type ReactNode,
} from "react";
import { User } from "@/types/medicine";
import {
  getCurrentUser,
  loginUser,
  registerUser,
  logoutUser,
  updateUserProfile as apiUpdateProfile,
  changeUserPassword as apiChangePassword,
} from "@/lib/api";

interface AuthState {
  user: User | null;
  isLoading: boolean;
}

interface AuthContextValue extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  updateProfile: (data: { name?: string; email?: string }) => Promise<void>;
  changePassword: (data: { current_password: string; new_password: string }) => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    isLoading: true,
  });

  // Rehydrate current user session from FastAPI HttpOnly cookie on mount
  const refreshUser = useCallback(async () => {
    try {
      const user = await getCurrentUser();
      setState({ user, isLoading: false });
    } catch {
      setState({ user: null, isLoading: false });
    }
  }, []);

  useEffect(() => {
    getCurrentUser()
      .catch(() => null)
      .then((user) => setState({ user, isLoading: false }));
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const res = await loginUser({ email, password });
    setState({ user: res.user, isLoading: false });
  }, []);

  const register = useCallback(async (name: string, email: string, password: string) => {
    const res = await registerUser({ name, email, password });
    setState({ user: res.user, isLoading: false });
  }, []);

  const logout = useCallback(async () => {
    try {
      await logoutUser();
    } finally {
      setState({ user: null, isLoading: false });
    }
  }, []);

  const updateProfile = useCallback(async (data: { name?: string; email?: string }) => {
    const res = await apiUpdateProfile(data);
    setState({ user: res.user, isLoading: false });
  }, []);

  const changePassword = useCallback(async (data: { current_password: string; new_password: string }) => {
    await apiChangePassword(data);
    // Refresh user state after password change
    await refreshUser();
  }, [refreshUser]);

  return (
    <AuthContext.Provider
      value={{
        ...state,
        login,
        register,
        logout,
        updateProfile,
        changePassword,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}

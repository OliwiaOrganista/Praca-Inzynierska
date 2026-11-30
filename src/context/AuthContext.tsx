import React, { createContext, useContext, useEffect, useState } from 'react';

type Role = 'ADMIN' | 'MANAGER' | 'EMPLOYEE';

type AuthState = {
  token: string | null;
  role: Role | null;
  userId: string | null;
  darkMode: boolean;
  setDarkMode: (enabled: boolean) => void;
  login: (token: string, role: Role, userId: string) => void;
  logout: () => void;
};

function getTokenIdentity() {
  const token = localStorage.getItem('token');
  if (!token) {
    return { userId: null };
  }

  try {
    const encodedPayload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    const payload = JSON.parse(atob(encodedPayload.padEnd(Math.ceil(encodedPayload.length / 4) * 4, '=')));
    return {
      userId: typeof payload.sub === 'string' ? payload.sub : null,
    };
  } catch {
    return { userId: null };
  }
}

const AuthContext = createContext<AuthState | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('token'));
  const [role, setRole] = useState<Role | null>(() => (localStorage.getItem('role') as Role | null));
  const [userId, setUserId] = useState<string | null>(() => localStorage.getItem('userId') || getTokenIdentity().userId);
  const [darkMode, setDarkModeState] = useState(() => {
    const storedUserId = localStorage.getItem('userId') || getTokenIdentity().userId;
    return storedUserId ? localStorage.getItem(`theme:${storedUserId}`) === 'dark' : false;
  });

  useEffect(() => {
    if (token) {
      localStorage.setItem('token', token);
    } else {
      localStorage.removeItem('token');
    }
    if (role) {
      localStorage.setItem('role', role);
    } else {
      localStorage.removeItem('role');
    }
    if (userId) {
      localStorage.setItem('userId', userId);
    } else {
      localStorage.removeItem('userId');
    }
  }, [token, role, userId]);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', Boolean(token && darkMode));
    if (token && userId) {
      localStorage.setItem(`theme:${userId}`, darkMode ? 'dark' : 'light');
    }
  }, [darkMode, token, userId]);

  const value: AuthState = {
    token,
    role,
    userId,
    darkMode,
    setDarkMode(enabled) {
      setDarkModeState(enabled);
    },
    login(nextToken, nextRole, nextUserId) {
      localStorage.setItem('token', nextToken);
      localStorage.setItem('role', nextRole);
      localStorage.setItem('userId', nextUserId);
      setToken(nextToken);
      setRole(nextRole);
      setUserId(nextUserId);
      setDarkModeState(localStorage.getItem(`theme:${nextUserId}`) === 'dark');
    },
    logout() {
      localStorage.removeItem('token');
      localStorage.removeItem('role');
      localStorage.removeItem('userId');
      localStorage.removeItem('userEmail');
      setToken(null);
      setRole(null);
      setUserId(null);
    },
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}

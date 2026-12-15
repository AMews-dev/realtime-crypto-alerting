
import { create } from 'zustand';

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
).replace(/\/+$/, '');

interface User {
  id?: number;
  email: string;
  is_admin?: boolean;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;

  login: (user: User) => void;
  logout: () => void;
  checkAuth: () => Promise<void>;
}

let checkAuthPromise: Promise<void> | null = null;

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  isLoading: true,

  login: (user) => {
    set({
      user,
      isAuthenticated: true,
      isLoading: false,
    });
  },

  logout: () => {
    set({
      user: null,
      isAuthenticated: false,
      isLoading: false,
    });
  },

  checkAuth: async () => {
    if (checkAuthPromise) {
      return checkAuthPromise;
    }

    checkAuthPromise = (async () => {
      try {
        let response = await fetch(`${API_BASE_URL}/api/auth/me`, {
          credentials: 'include',
        });

        if (response.status === 401) {
          const refreshResponse = await fetch(
            `${API_BASE_URL}/api/auth/refresh`,
            {
              method: 'POST',
              credentials: 'include',
            }
          );

          if (!refreshResponse.ok) {
            set({
              user: null,
              isAuthenticated: false,
              isLoading: false,
            });
            return;
          }

          response = await fetch(`${API_BASE_URL}/api/auth/me`, {
            credentials: 'include',
          });
        }

        if (!response.ok) {
          set({
            user: null,
            isAuthenticated: false,
            isLoading: false,
          });
          return;
        }

        const user: User = await response.json();

        set({
          user,
          isAuthenticated: true,
          isLoading: false,
        });

      } catch (error) {
        console.error('Authentifizierung fehlgeschlagen:', error);

        set({
          user: null,
          isAuthenticated: false,
          isLoading: false,
        });

      } finally {
        checkAuthPromise = null;
      }
    })();

    return checkAuthPromise;
  },
}));

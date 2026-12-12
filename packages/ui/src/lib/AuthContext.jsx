// Slice 1 stub: real auth lands in slice 2 (own accounts on the API).
// Keeps the old useAuth() surface so site components port unchanged.
export function useAuth() {
  return {
    user: null,
    isAuthenticated: false,
    isLoadingAuth: false,
    authError: null,
    navigateToLogin: () => {
      window.location.href = "/login";
    },
    logout: () => {},
    refresh: () => {},
  };
}

export function AuthProvider({ children }) {
  return children;
}

import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import api from "../lib/api";
import AuthContext from "./auth-context";

const TOKEN_KEY = "parkeasy_access_token";
const USER_KEY = "parkeasy_user";
const DEMO_KEY = "parkeasy_demo_session";

function readStoredUser() {
  try {
    const stored = localStorage.getItem(USER_KEY);
    return stored ? JSON.parse(stored) : null;
  } catch {
    localStorage.removeItem(USER_KEY);
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState(readStoredUser);
  const [isDemo, setIsDemo] = useState(() => localStorage.getItem(DEMO_KEY) === "true" || readStoredUser()?.email?.endsWith("@parkeasy.local"));
  const [loading, setLoading] = useState(
    () => Boolean(localStorage.getItem(TOKEN_KEY)),
  );

  useEffect(() => {
    let active = true;

    if (!token) {
      return () => {
        active = false;
      };
    }

    api
      .get("/auth/me")
      .then(({ data }) => {
        if (!active) return;

        setUser(data);
        localStorage.setItem(USER_KEY, JSON.stringify(data));
      })
      .catch((error) => {
        if (!active) return;

        if (error?.response?.status === 401) {
          localStorage.removeItem(TOKEN_KEY);
          localStorage.removeItem(USER_KEY);
          setToken(null);
          setUser(null);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [token]);

  const login = useCallback(async (credentials, expectedRole = "user") => {
    const { data } = await api.post("/auth/login", credentials);

    if (data.user?.role !== expectedRole) {
      throw new Error(
        expectedRole === "admin"
          ? "This account does not have administrator access."
          : "Administrator accounts must use the Admin Login page."
      );
    }

    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    localStorage.removeItem(DEMO_KEY);
    setIsDemo(false);
    setUser(data.user);
    setLoading(true);
    setToken(data.access_token);

    return data;
  }, []);

  const loginDemo = useCallback(async (role) => {
    if (!["user", "admin"].includes(role)) {
      throw new Error("Invalid demo account type");
    }

    const { data } = await api.post(`/auth/demo/${role}`);

    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    localStorage.setItem(DEMO_KEY, "true");
    setIsDemo(true);

    setUser(data.user);
    setLoading(true);
    setToken(data.access_token);

    return data;
  }, []);

  const register = useCallback(async (details) => {
    const { data } = await api.post("/auth/register", details);
    return data;
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    localStorage.removeItem(DEMO_KEY);
    setIsDemo(false);
    setToken(null);
    setUser(null);
    setLoading(false);
  }, []);

  const value = useMemo(
    () => ({
      user,
      token,
      loading,
      isAuthenticated: Boolean(token && user),
      isDemo,
      isAdmin: user?.role === "admin",
      login,
      loginDemo,
      register,
      logout,
    }),
    [user, token, loading, isDemo, login, loginDemo, register, logout],
  );

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}


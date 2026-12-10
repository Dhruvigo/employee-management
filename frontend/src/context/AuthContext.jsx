import { createContext, useContext, useState, useEffect, useRef } from "react";

const AuthContext = createContext(null);

const isTokenExpired = (token) => {
  if (!token) return true;

  try {
    const payload = JSON.parse(atob(token.split(".")[1]));
    const expirationTime = payload.exp * 1000;

    return Date.now() >= expirationTime;
  } catch (error) {
    return true;
  }
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const storedUser = localStorage.getItem("user");

    return storedUser ? JSON.parse(storedUser) : null;
  });

  const logoutTimer = useRef(null);

  const login = (userData) => {
    setUser(userData);
    localStorage.setItem("user", JSON.stringify(userData));
  };

  const logout = () => {
    if (logoutTimer.current) {
      clearTimeout(logoutTimer.current);
      logoutTimer.current = null;
    }

    setUser(null);

    localStorage.removeItem("user");
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");

    window.location.replace("/login");
  };

  useEffect(() => {
    if (!user) return;

    const token = localStorage.getItem("access_token");
    console.log(`Access token: ${token}`);

    if (!token) {
      logout();
      return;
    }

    if (isTokenExpired(token)) {
      logout();
      return;
    }

    const payload = JSON.parse(atob(token.split(".")[1]));
    const expirationTime = payload.exp * 1000;
    const remainingTime = expirationTime - Date.now();

    console.log(`Token will expire in ${remainingTime / 1000} seconds`);
    logoutTimer.current = setTimeout(() => {
      logout();
    }, remainingTime);

    return () => {
      if (logoutTimer.current) {
        clearTimeout(logoutTimer.current);
      }
    };
  }, [user]);

  return (
    <AuthContext.Provider
      value={{
        user,
        login,
        logout,
        isAuthenticated: !!user,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}

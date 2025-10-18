import React, { createContext, useContext, useState, useEffect } from 'react';
import AuthService from '../services/AuthService';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchUser = async () => {
      if (AuthService.isAuthenticated()) {
        const currentUser = await AuthService.getCurrentUser();
        if (currentUser) {
          setUser(currentUser);
        }
      }
      setLoading(false);
    };
    fetchUser();
  }, []);

  const handleLogin = async (username, password) => {
    try {
      const response = await AuthService.login({ username, password });
      // Fetch user immediately after login
      const currentUser = await AuthService.getCurrentUser();
      setUser(currentUser);
      return { success: true, role: response.role };
    } catch (error) {
      // Clear any stale user data on login failure
      setUser(null);
      return { success: false, error: error.response?.data?.detail || 'Login failed' };
    }
  };

  const handleLogout = async () => {
    setUser(null); // Set user to null immediately
    try {
      await AuthService.logout();
    } catch (error) {
      console.error('Logout error:', error);
    }
    // Clear local storage to ensure clean state
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    // Redirect to login page
    window.location.href = '/';
  };

  const value = {
    user,
    loading,
    login: handleLogin,
    logout: handleLogout,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

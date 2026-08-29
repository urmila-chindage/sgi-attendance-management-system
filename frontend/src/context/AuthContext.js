import React, { createContext, useContext, useState, useEffect } from 'react';
import { authAPI } from '../lib/api';

const AuthContext = createContext(null);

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
  const [error, setError] = useState(null);
  const [selectedVertical, setSelectedVerticalState] = useState(
    () => localStorage.getItem('sgi_selected_vertical') || null
  );

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    const token = localStorage.getItem('sgi_token');
    const savedUser = localStorage.getItem('sgi_user');
    
    if (token && savedUser) {
      try {
        const response = await authAPI.getMe();
        setUser(response.data);
      } catch (err) {
        localStorage.removeItem('sgi_token');
        localStorage.removeItem('sgi_user');
        setUser(null);
      }
    }
    setLoading(false);
  };

  const login = async (credentials) => {
    try {
      setError(null);
      const response = await authAPI.login(credentials);
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('sgi_token', access_token);
      localStorage.setItem('sgi_user', JSON.stringify(userData));
      setUser(userData);
      
      return userData;
    } catch (err) {
      const message = err.response?.data?.detail || 'Login failed';
      setError(message);
      throw new Error(message);
    }
  };

  const register = async (userData) => {
    try {
      setError(null);
      const response = await authAPI.register(userData);
      const { access_token, user: newUser } = response.data;
      
      localStorage.setItem('sgi_token', access_token);
      localStorage.setItem('sgi_user', JSON.stringify(newUser));
      setUser(newUser);
      
      return newUser;
    } catch (err) {
      const message = err.response?.data?.detail || 'Registration failed';
      setError(message);
      throw new Error(message);
    }
  };

  const logout = () => {
    localStorage.removeItem('sgi_token');
    localStorage.removeItem('sgi_user');
    localStorage.removeItem('sgi_selected_vertical');
    setUser(null);
    setSelectedVerticalState(null);
  };

  const updateUser = (updatedFields) => {
    setUser(prev => {
      const updated = { ...prev, ...updatedFields };
      localStorage.setItem('sgi_user', JSON.stringify(updated));
      return updated;
    });
  };

  const setSelectedVertical = (verticalId) => {
    if (verticalId) {
      localStorage.setItem('sgi_selected_vertical', verticalId);
    } else {
      localStorage.removeItem('sgi_selected_vertical');
    }
    setSelectedVerticalState(verticalId);
  };

  return (
    <AuthContext.Provider value={{ user, loading, error, login, register, logout, checkAuth, updateUser, selectedVertical, setSelectedVertical }}>
      {children}
    </AuthContext.Provider>
  );
};

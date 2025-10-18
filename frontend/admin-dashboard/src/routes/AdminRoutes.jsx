import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from '../contexts/auth-context';
import Dashboard from '../admin/Dashboard';

const AdminRoutes = () => {
  const { user, loading } = useAuth();

  if (loading) {
    return <div>Loading...</div>;
  }

  if (!user) {
    return <Navigate to="/" replace />;
  }

  // Force re-render when user changes (after logout/login)
  if (!user.id) {
    return <Navigate to="/" replace />;
  }

  return (
    <Routes>
      <Route path="/dashboard" element={<Dashboard />} />
      {/* Add more admin routes here */}
    </Routes>
  );
};

export default AdminRoutes;

import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from '../contexts/auth-context';
import SupervisorDashboard from '../supervisor/Dashboard';

const SupervisorRoutes = () => {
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
      <Route path="/dashboard" element={<SupervisorDashboard />} />
      {/* Add more supervisor routes here */}
    </Routes>
  );
};

export default SupervisorRoutes;
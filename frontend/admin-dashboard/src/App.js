import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './contexts/auth-context';
import Login from './auth/login';
import AdminRoutes from './routes/AdminRoutes';
import SupervisorRoutes from './routes/SupervisorRoutes';
import './App.css';

function App() {
  return (
    <AuthProvider>
      <Router>
        <Routes>
          {/* Login Route */}
          <Route path="/" element={<Login />} />

          {/* admin Routes */}
          <Route path="/admin/*" element={<AdminRoutes />} />
          {/* supervisor routes */}
          <Route path="/supervisor/*" element={<SupervisorRoutes />} />
        </Routes>
      </Router>
    </AuthProvider>
  );
}

export default App;

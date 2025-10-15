import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import AdminRoutes from './routes/AdminRoutes';
import SupervisorRoutes from './routes/SupervisorRoutes';
import './App.css';

function App() {
  return (
    <Router>
      <Routes>
        {/* Login Routes */}
        
        {/* admin Routes */}
        <Route path="/admin/*" element={<AdminRoutes />} />
        {/* supervisor routes */}
        <Route path="/supervisor/*" element={<SupervisorRoutes />} />
      </Routes>
    </Router>
  );
}

export default App;

import React from 'react';
import { Routes, Route } from 'react-router-dom';
import SupervisorDashboard from '../supervisor/Dashboard';


const SupervisorRoutes = () => {
    return (
        <Routes>
        <Route path="/dashboard" element={<SupervisorDashboard />} />
        {/* Add more supervisor routes here */}
        </Routes>
    );
    }

export default SupervisorRoutes;
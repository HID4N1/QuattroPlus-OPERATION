import React from 'react';
import { useAuth } from '../contexts/auth-context';
import AnalyticsService from '../services/AnalyticsService';
import './styles/Header.css';

const Header = () => {
  const { user, logout } = useAuth();

  const handleLogout = () => {
    if (window.confirm('Are you sure you want to logout?')) {
      logout();
    }
  };

  const handleDownloadReport = async () => {
    try {
      await AnalyticsService.downloadDailyReport();
    } catch (error) {
      alert('Failed to download daily report. Please try again.');
      console.error('Download error:', error);
    }
  };

  const formatDate = () => {
    const now = new Date();
    return now.toLocaleDateString('en-US', {
      weekday: 'long',
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  return (
    <header className="header">
      <div className="left-section">
        <button
          onClick={handleDownloadReport}
          className="download-btn"
          title="Download Daily Report"
        >
          Daily Report
        </button>
        <span className="date">
          {formatDate()} |
        </span>
        <span className="welcome">
         Welcome, {user?.first_name ? `${user.first_name} ${user.last_name || ''}`.trim() : user?.username || 'User'}
        </span>
      </div>
      <div className="right-section">
        <button
          onClick={handleLogout}
          className="logout-btn"
        >
          Logout
        </button>
      </div>
    </header>
  );
};

export default Header;

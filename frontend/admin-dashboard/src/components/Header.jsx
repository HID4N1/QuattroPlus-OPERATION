
import React, { useState } from 'react';
import { useAuth } from '../contexts/auth-context';
import AnalyticsService from '../services/AnalyticsService';
import './styles/Header.css';

const Header = () => {
  const { user, logout } = useAuth();
  const [selectedDate, setSelectedDate] = useState(() => {
    // Default to today's date in YYYY-MM-DD format
    return new Date().toISOString().split('T')[0];
  });

  const handleLogout = () => {
    if (window.confirm('Are you sure you want to logout?')) {
      logout();
    }
  };

  const handleDownloadReport = async () => {
    try {
      await AnalyticsService.downloadDailyReport(selectedDate);
    } catch (error) {
      alert('Failed to download daily report. Please try again.');
      console.error('Download error:', error);
    }
  };

  const formatDisplayDate = (dateString) => {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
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
          title="Download Report for Selected Date"
        >
          Download Report
        </button>
        <span className="date-selector">
          <label htmlFor="date-picker" className="date-label">Select Date:</label>
          <input
            type="date"
            id="date-picker"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            className="date-picker"
            max={new Date().toISOString().split('T')[0]} // Prevent future dates
          />
        </span>
        <span className="date-display">
          {formatDisplayDate(selectedDate)} |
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

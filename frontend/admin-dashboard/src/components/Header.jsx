import React from 'react';
import { useAuth } from '../contexts/auth-context';
import './styles/Header.css';

const Header = () => {
  const { user, logout } = useAuth();

  const handleLogout = () => {
    if (window.confirm('Are you sure you want to logout?')) {
      logout();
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

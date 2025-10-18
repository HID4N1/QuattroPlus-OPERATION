import React from 'react';
import './styles/StatsCard.css';

const StatsCard = ({ title, value }) => {
  return (
    <div className="stats-card">
      <h3 className="text-lg font-semibold text-gray-700">{title}</h3>
      <p className="text-3xl font-bold text-blue-600 mt-2">{value || 0}</p>
    </div>
  );
};

export default StatsCard;

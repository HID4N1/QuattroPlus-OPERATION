import React from 'react';
import './styles/GiftStatsCard.css';

const GiftStatsCard = ({ gift }) => {
  return (
    <div className="gift-stats-card">
      <h3 className="text-lg font-semibold text-gray-700">{gift.name}</h3>
      <p className="text-sm text-gray-500">Range: {gift.range}</p>
      <div className="stats-grid">
        <div className="stat-item">
          <span className="stat-label">Stock:</span>
          <span className="stat-value">{gift.stock_quantity}</span>
        </div>
        <div className="stat-item">
          <span className="stat-label">Claimed:</span>
          <span className="stat-value">{gift.claimed_count}</span>
        </div>
        <div className="stat-item">
          <span className="stat-label">Remaining:</span>
          <span className="stat-value">{gift.remaining}</span>
        </div>
      </div>
    </div>
  );
};

export default GiftStatsCard;

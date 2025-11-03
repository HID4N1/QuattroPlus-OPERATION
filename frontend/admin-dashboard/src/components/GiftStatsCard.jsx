import React from 'react';
import './styles/GiftStatsCard.css';

const GiftStatsCard = ({ gift }) => {
  return (
    <div className="gift-stats-list-item">
      <div className="gift-info">
        <span className="gift-name">{gift.name}</span>
        <span className="gift-range">({gift.range})</span>
      </div>
      <div className="gift-stats">
        <span className="stat">Stock: {gift.stock_quantity}</span>
        <span className="stat">Claimed: {gift.claimed_count}</span>
        <span className="stat">Remaining: {gift.remaining}</span>
      </div>
    </div>
  );
};

export default GiftStatsCard;

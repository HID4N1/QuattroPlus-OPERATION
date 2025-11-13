import React, { useEffect, useState } from 'react';
import QuotaService from '../services/QuotaService';
import './styles/QuotaControl.css';

const QuotaControl = () => {
  const [quotaData, setQuotaData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchQuotaData = async () => {
      try {
        const data = await QuotaService.getCurrentStatus('global');
        setQuotaData(data);
      } catch (err) {
        setError('Failed to load quota data');
        console.error('Error fetching quota data:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchQuotaData();
  }, []);

  const getProgressPercentage = (actual, target) => {
    if (target === 0) return 0;
    return Math.min((actual / target) * 100, 100);
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed':
        return '#10b981'; // green
      case 'active':
        return '#3b82f6'; // blue
      case 'adjusted':
        return '#f59e0b'; // amber
      case 'closed':
        return '#6b7280'; // gray
      default:
        return '#6b7280';
    }
  };

  if (loading) {
    return (
      <div className="quota-control-card">
        <div className="quota-control-header">
          <h3>Quota Control</h3>
        </div>
        <div className="quota-loading">
          <div className="loading-spinner"></div>
          <p>Loading quota data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="quota-control-card">
        <div className="quota-control-header">
          <h3>Quota Control</h3>
        </div>
        <div className="quota-error">
          <p>Error: {error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="quota-control-card">
      <div className="quota-control-header">
        <h3>Quota Control</h3>
        <p>Daily quota completion progress</p>
      </div>

      <div className="quota-days-container">
        {quotaData
          .filter((day) => day.day >= 1 && day.day <= 14)
          .map((day) => {
            const progress = getProgressPercentage(day.actual, day.target);
            const statusColor = getStatusColor(day.status);

            return (
              <div key={day.day} className="quota-day-item">
                <div className="quota-day-header">
                  <span className="day-number">Day {day.day}</span>
                </div>

                <div className="quota-progress-container">
                  <div className="quota-progress-bar">
                    <div
                      className="quota-progress-fill"
                      style={{
                        width: `${progress}%`,
                        backgroundColor: statusColor,
                      }}
                    ></div>
                  </div>
                  <div className="quota-progress-text">
                    <span className="actual-winners">{day.actual}</span>
                    <span className="target-winners">/ {day.target}</span>
                    <span className="progress-percentage">{progress.toFixed(1)}%</span>
                  </div>
                </div>

                <div className="quota-status">
                  <span
                    className="status-indicator"
                    style={{ backgroundColor: statusColor }}
                  ></span>
                  <span className="status-text">{day.status}</span>
                </div>
              </div>
            );
          })}
      </div>
    </div>
  );
};

export default QuotaControl;

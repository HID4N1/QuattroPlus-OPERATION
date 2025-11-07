import React, { useEffect, useState } from 'react';
import AnalyticsService from '../services/AnalyticsService';
import BarGraphWinnersperPOS from '../components/BarGraphWinnersperPOS';
import BarGraphWinnersRanges from '../components/BarGraphWinnersRanges';
import CourbeGraphWinnersByDate from '../components/CourbeGraphWinnersByDate';
import PieGraphTotalPlays from '../components/PieGraphTotalPlays';
import StatsCard from '../components/StatsCard';
import GiftStatsCard from '../components/GiftStatsCard';
import Header from '../components/Header';
import '../styles/Dashboard.css';

const Dashboard = () => {
  const [data, setData] = useState({
    winnersPerPOS: [],
    winnersPerRange: [],
    winnersPerDay: [],
    posStatistics: [],
    totalPlays: [],
    giftClaims: [],
    giftStockLevels: [],
    giftStockHistory: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const stats = await AnalyticsService.getAllStatistics();
        setData(stats);
      } catch (err) {
        setError('Failed to load analytics data');
        console.error('Error fetching data:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="dashboard-container">
        <Header />
        <div className="dashboard-content">
          <div className="loading-state">
            <div className="loading-spinner"></div>
            <p>Loading dashboard data...</p>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard-container">
        <Header />
        <div className="dashboard-content">
          <div className="error-state">
            <p>Error: {error}</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="dashboard-container">
      <Header />
      
      <div className="dashboard-content">
        {/* Dashboard Header */}
        <div className="dashboard-header">
          <h1 className="dashboard-title">Supervisor Dashboard</h1>
          <p className="dashboard-subtitle">Track performance metrics and monitor your point of sale operations</p>
        </div>

        <div className="dashboard-main">
          {/* Key Metrics Section */}
          <section className="stats-section">
            <div className="stats-cards-container">
              <StatsCard 
                title="Total Winners" 
                value={data.winnersPerPOS.reduce((sum, item) => sum + item.winners_count, 0)} 
              />
              <StatsCard 
                title="Total Plays" 
                value={data.totalPlays.reduce((sum, item) => sum + item.total_plays, 0)} 
              />
              <StatsCard 
                title="Active POS" 
                value={data.posStatistics.length} 
              />
              <StatsCard 
                title="Total Gift Stock" 
                value={data.giftStockLevels.reduce((sum, item) => sum + item.stock_quantity, 0)} 
              />
            </div>
          </section>

          {/* Performance Analytics Section */}
          <section className="dashboard-section">
            <h2 className="section-title">Performance Analytics</h2>
            <div className="charts-container">
              <div className="chart-card">
                <BarGraphWinnersperPOS data={data.winnersPerPOS} />
              </div>
              <div className="chart-card">
                <BarGraphWinnersRanges data={data.winnersPerRange} />
              </div>
              <div className="chart-card">
                <CourbeGraphWinnersByDate data={data.winnersPerDay} />
              </div>
              <div className="chart-card">
                <PieGraphTotalPlays data={data.totalPlays} />
              </div>
            </div>
          </section>

          {/* Gift Inventory Section */}
          <section className="dashboard-section">
            <h2 className="section-title">Gift Inventory Status</h2>
            <div className="gift-stats-list-container">
              {data.giftStatistics && data.giftStatistics.length > 0 ? (
                data.giftStatistics.map((gift, index) => (
                  <GiftStatsCard key={index} gift={gift} />
                ))
              ) : (
                <div className="empty-state">
                  <p>No gift statistics available</p>
                </div>
              )}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;

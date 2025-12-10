import React, { useEffect, useState } from 'react';
import AnalyticsService from '../services/AnalyticsService';
import BarGraphWinnersperPOS from '../components/BarGraphWinnersperPOS';
import BarGraphWinnersRanges from '../components/BarGraphWinnersRanges';
import CourbeGraphWinnersByDate from '../components/CourbeGraphWinnersByDate';
import PieGraphTotalPlays from '../components/PieGraphTotalPlays';
import StatsCard from '../components/StatsCard';
import GiftStatsCard from '../components/GiftStatsCard';
import AgentList from '../components/AgentList';
import SupervisorList from '../components/SupervisorList';
import POSList from '../components/POSList';
import QuotaControl from '../components/QuotaControl';
import POSLimitsManager from '../components/POSLimitsManager';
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
    giftStatistics: [],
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
          <h1 className="dashboard-title">Admin Dashboard</h1>
          <p className="dashboard-subtitle">Monitor your game analytics and manage your team</p>
        </div>

        <div className="dashboard-main">
          {/* Stats Cards Section */}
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

          {/* Main Content: Charts and Lists */}
          <div className="charts-and-lists">
            {/* Quota Control Section */}
            <section className="quota-section">
              <div className="quota-card">
                <QuotaControl />
                <POSLimitsManager />
              </div>
            </section>

            {/* Charts Section */}
            <section className="charts-section">
              <h2 className="section-title">Analytics Overview</h2>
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

              {/* Gift Statistics Section */}
              <div className="gift-stats-section">
                <h2 className="section-title">Gift Statistics</h2>
                <div className="gift-stats-list-container">
                  {data.giftStatistics.map((gift, index) => (
                    <GiftStatsCard key={index} gift={gift} />
                  ))}
                </div>
              </div>
            </section>

            {/* User Lists Section */}
            <section className="lists-section">
              <SupervisorList />
              <AgentList />
              <POSList />
            </section>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;

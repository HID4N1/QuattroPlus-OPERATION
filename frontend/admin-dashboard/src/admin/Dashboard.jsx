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
    return <div className="p-6">Loading...</div>;
  }

  if (error) {
    return <div className="p-6">Error: {error}</div>;
  }

  return (
    <div className="dashboard-container">
      <Header />
      <div className="p-6 pt-24">
        <h1 className="text-3xl font-bold mb-6">Admin Dashboard</h1>

        <div className="dashboard-main">
          {/* Stats Cards at the top */}
          <div className="stats-section">
            <div className="stats-cards-container">
              <StatsCard title="Total Winners" value={data.winnersPerPOS.reduce((sum, item) => sum + item.winners_count, 0)} />
              <StatsCard title="Total Plays" value={data.totalPlays.reduce((sum, item) => sum + item.total_plays, 0)} />
              <StatsCard title="Active POS" value={data.posStatistics.length} />
              <StatsCard title="Total Gift Stock" value={data.giftStockLevels.reduce((sum, item) => sum + item.stock_quantity, 0)} />
            </div>
          </div>

          {/* Charts and Lists side by side */}
          <div className="charts-and-lists">
            {/* Charts */}
            <div className="charts-section">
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
           {/* Gift Statistics Cards */}
          <div className="gift-stats-section">
            <h2 className="text-2xl font-bold mb-4">Gift Statistics</h2>
              <div className="gift-stats-cards-container">
                {data.giftStatistics.map((gift, index) => (
                  <GiftStatsCard key={index} gift={gift} />
                ))}
              </div>
          </div>
            </div>

            {/* User Lists */}
            <div className="lists-section">
              <div className="grid grid-cols-1 gap-6">
                <SupervisorList />
                <br />
                <AgentList />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;

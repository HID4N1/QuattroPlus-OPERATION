import React, { useState, useEffect } from 'react';
import axios from 'axios';
import QuotaService from '../services/QuotaService';
import '../styles/POSLimitsManager.css';

const POSLimitsManager = () => {
  const [quotas, setQuotas] = useState([]);
  const [posLimits, setPosLimits] = useState([]);
  const [posList, setPosList] = useState([]);
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
  const [loading, setLoading] = useState(false);
  const [editingLimit, setEditingLimit] = useState(null);
  const [currentWinners, setCurrentWinners] = useState({});
  const [calculatedLimits, setCalculatedLimits] = useState({});
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (posList.length > 0 && selectedDate) {
      fetchDateSpecificData();
    }
  }, [selectedDate]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [quotasRes, posListRes] = await Promise.all([
        QuotaService.listQuotas(),
        axios.get('http://localhost:8000/api/points-of-sale/', {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`
          }
        })
      ]);

      setQuotas(quotasRes);
      setPosList(posListRes.data);
      await fetchDateSpecificData();
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchDateSpecificData = async () => {
    try {
      const [posLimitsRes, calculatedLimitsRes] = await Promise.all([
        QuotaService.getPosLimits(selectedDate),
        QuotaService.getPosCalculatedLimits(selectedDate)
      ]);

      setPosLimits(posLimitsRes);
      setCalculatedLimits(calculatedLimitsRes);
      await fetchCurrentWinners();
    } catch (error) {
      console.error('Error fetching date-specific data:', error);
      setPosLimits([]);
      setCalculatedLimits({});
      setCurrentWinners({});
    }
  };

  const fetchCurrentWinners = async () => {
    try {
      const activePosList = posList.filter(pos => pos.active);
      if (activePosList.length === 0) {
        setCurrentWinners({});
        return;
      }

      const winnersPromises = activePosList.map(async (pos) => {
        try {
          const winners = await QuotaService.getPosCurrentWinners(selectedDate, pos.id);
          return { posId: pos.id, winners };
        } catch (error) {
          console.error(`Error fetching winners for POS ${pos.id}:`, error);
          return { posId: pos.id, winners: { A: 0, B: 0, C: 0 } };
        }
      });

      const winnersResponses = await Promise.all(winnersPromises);
      const winnersData = {};
      
      winnersResponses.forEach(({ posId, winners }) => {
        winnersData[posId] = winners;
      });

      setCurrentWinners(winnersData);
    } catch (error) {
      console.error('Error fetching current winners:', error);
      setCurrentWinners({});
    }
  };

  const handleSyncLimits = async () => {
    try {
      setSyncing(true);
      await QuotaService.syncPosLimits();
      await fetchData();
      alert('POS limits synced successfully!');
    } catch (error) {
      console.error('Error syncing POS limits:', error);
      alert('Error syncing POS limits. Please try again.');
    } finally {
      setSyncing(false);
    }
  };

  const handleRedistributeDayLimits = async () => {
    try {
      await QuotaService.redistributeDayLimits(selectedDate);
      await fetchData();
      alert(`POS limits redistributed for ${selectedDate}!`);
    } catch (error) {
      console.error('Error redistributing day limits:', error);
      alert('Error redistributing day limits. Please try again.');
    }
  };

  const getCurrentQuota = () => {
    let quota = quotas.find(q => q.day === selectedDate);
    if (!quota) {
      quota = quotas.find(q => {
        try {
          const quotaDate = new Date(q.day).toISOString().split('T')[0];
          return quotaDate === selectedDate;
        } catch (e) {
          return false;
        }
      });
    }
    return quota || null;
  };

  const getPosLimit = (posId) => {
    const limit = posLimits.find(l => l.pos === posId);
    return limit || null;
  };

  const getCurrentWinners = (posId, range) => {
    return currentWinners[posId]?.[range] || 0;
  };

  const hasQuotaForDate = () => {
    return quotas.some(q => {
      let matches = q.day === selectedDate;
      if (!matches) {
        try {
          const quotaDate = new Date(q.day).toISOString().split('T')[0];
          matches = quotaDate === selectedDate;
        } catch (e) {
          matches = false;
        }
      }
      return matches;
    });
  };

  const handleSaveLimit = async (posId, limits) => {
    try {
      const payload = {
        day: selectedDate,
        pos: posId,
        max_winners_a: limits.a,
        max_winners_b: limits.b,
        max_winners_c: limits.c,
        is_active: true
      };

      if (editingLimit && editingLimit.pos === posId) {
        await QuotaService.updatePosLimit(editingLimit.id, payload);
      } else {
        await QuotaService.createPosLimit(payload);
      }

      await fetchData();
      setEditingLimit(null);
    } catch (error) {
      console.error('Error saving POS limit:', error);
      alert('Error saving POS limit. Please try again.');
    }
  };

  const handleDeleteLimit = async (limitId) => {
    try {
      await QuotaService.deletePosLimit(limitId);
      await fetchData();
    } catch (error) {
      console.error('Error deleting POS limit:', error);
      alert('Error deleting POS limit. Please try again.');
    }
  };

  const getUsagePercentage = (current, limit) => {
    if (limit === 0) return 0;
    return Math.min((current / limit) * 100, 100);
  };

  const getUsageColor = (percentage) => {
    if (percentage >= 90) return 'pos-limits-progress--red';
    if (percentage >= 75) return 'pos-limits-progress--yellow';
    return 'pos-limits-progress--green';
  };

  const getStatusClass = (limit, current) => {
    if (!limit) return 'pos-limits-status--auto';
    
    const hasReached = current >= limit;
    return hasReached ? 'pos-limits-status--full' : 'pos-limits-status--limited';
  };

  const getStatusText = (limit, current) => {
    if (!limit) return 'Auto';
    
    const hasReached = current >= limit;
    return hasReached ? 'Full' : 'Limited';
  };

  const currentQuota = getCurrentQuota();
  const activePOS = posList.filter(pos => pos.active);

  return (
    <div className="pos-limits-container">
      <div className="pos-limits-wrapper">
        {/* Header */}
        <div className="pos-limits-header">
          <h1 className="pos-limits-title">POS Winner Limits</h1>
          <p className="pos-limits-subtitle">Manage winner limits for each Point of Sale</p>
          
          <div className="pos-limits-controls">
            <div className="pos-limits-date">
              <label>Date:</label>
              <input
                type="date"
                value={selectedDate}
                onChange={(e) => setSelectedDate(e.target.value)}
              />
            </div>
            
            <button
              onClick={handleSyncLimits}
              disabled={syncing}
              className="pos-limits-button pos-limits-button--sync"
            >
              {syncing ? 'Syncing...' : 'Sync All'}
            </button>
            
            <button
              onClick={handleRedistributeDayLimits}
              className="pos-limits-button pos-limits-button--redistribute"
            >
              Redistribute
            </button>
            
            <button
              onClick={fetchDateSpecificData}
              className="pos-limits-button pos-limits-button--refresh"
            >
              Refresh
            </button>
          </div>
        </div>

        {/* Daily Targets */}
        {currentQuota && (
          <div className="pos-limits-targets">
            <h2 className="pos-limits-targets-title">Daily Targets</h2>
            <div className="pos-limits-targets-grid">
              <div className="pos-limits-target-card">
                <div className="pos-limits-target-value">{currentQuota.target_a}</div>
                <div className="pos-limits-target-label">Range A Target</div>
              </div>
              <div className="pos-limits-target-card">
                <div className="pos-limits-target-value">{currentQuota.target_b}</div>
                <div className="pos-limits-target-label">Range B Target</div>
              </div>
              <div className="pos-limits-target-card">
                <div className="pos-limits-target-value">{currentQuota.target_c}</div>
                <div className="pos-limits-target-label">Range C Target</div>
              </div>
            </div>
          </div>
        )}

        {/* Loading State */}
        {loading ? (
          <div className="pos-limits-loading">
            <div className="pos-limits-spinner"></div>
            <div className="pos-limits-loading-text">Loading...</div>
          </div>
        ) : !hasQuotaForDate() ? (
          /* No Quota State */
          <div className="pos-limits-empty">
            <svg className="pos-limits-empty-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <h3 className="pos-limits-empty-title">No Quota Found</h3>
            <p className="pos-limits-empty-text">No quota exists for {new Date(selectedDate).toLocaleDateString()}</p>
            <div className="pos-limits-quotas-list">
              {quotas.map(q => (
                <span key={q.id} className="pos-limits-quota-item">
                  {q.day}: A{q.target_a} B{q.target_b} C{q.target_c}
                </span>
              ))}
            </div>
          </div>
        ) : (
          /* Main Content */
          <div className="pos-limits-content">
            <div className="pos-limits-content-header">
              <div className="pos-limits-filters">
                <span className="pos-limits-filter-label">
                  Showing limits for {new Date(selectedDate).toLocaleDateString()} 
                  ({posLimits.length} custom limits set)
                </span>
              </div>
            </div>

            <div className="pos-limits-cards">
              <div className="pos-limits-cards-grid">
                {activePOS.map((pos) => {
                  const limit = getPosLimit(pos.id);
                  const isEditing = editingLimit && editingLimit.pos === pos.id;

                  return (
                    <div key={pos.id} className="pos-limits-card">
                      <div className="pos-limits-card-header">
                        <h3 className="pos-limits-card-title">{pos.name}</h3>
                        <div>
                          <span className={`pos-limits-card-badge ${limit ? 'pos-limits-badge--custom' : 'pos-limits-badge--auto'}`}>
                            {limit ? 'Custom' : 'Auto'}
                          </span>
                          <button
                            onClick={() => setEditingLimit(limit ? {
                              id: limit.id, 
                              pos: pos.id, 
                              limits: {
                                a: limit.max_winners_a, 
                                b: limit.max_winners_b, 
                                c: limit.max_winners_c
                              }
                            } : {pos: pos.id, limits: {a: 0, b: 0, c: 0}})}
                            className="pos-limits-card-button"
                          >
                            {limit ? 'Edit' : 'Set'}
                          </button>
                        </div>
                      </div>

                      <div>
                        {['A', 'B', 'C'].map((range) => {
                          const currentLimit = limit ? limit[`max_winners_${range.toLowerCase()}`] : (calculatedLimits[pos.id]?.[range] || 0);
                          const current = getCurrentWinners(pos.id, range);
                          const percentage = getUsagePercentage(current, currentLimit);

                          return (
                            <div key={range} className="pos-limits-range">
                              <div className="pos-limits-range-header">
                                <span className="pos-limits-range-label">Range {range}</span>
                                <span className={`pos-limits-range-status ${getStatusClass(currentLimit, current)}`}>
                                  {getStatusText(currentLimit, current)}
                                </span>
                              </div>
                              
                              {isEditing ? (
                                <div>
                                  <input
                                    type="number"
                                    min="0"
                                    defaultValue={editingLimit.limits[range.toLowerCase()]}
                                    onChange={(e) => setEditingLimit({
                                      ...editingLimit, 
                                      limits: {
                                        ...editingLimit.limits, 
                                        [range.toLowerCase()]: parseInt(e.target.value) || 0
                                      }
                                    })}
                                    className="pos-limits-input"
                                    placeholder="Enter limit"
                                  />
                                  <div className="pos-limits-input-small">
                                    Current: {current}
                                  </div>
                                </div>
                              ) : (
                                <div>
                                  <div className="pos-limits-range-values">
                                    <span className="pos-limits-range-value">Limit: {currentLimit}</span>
                                    <span className="pos-limits-range-value">Current: {current}</span>
                                  </div>
                                  <div className="pos-limits-progress">
                                    <div
                                      className={`pos-limits-progress-bar ${getUsageColor(percentage)}`}
                                      style={{ width: `${percentage}%` }}
                                    ></div>
                                  </div>
                                  <div className="pos-limits-range-percentage">
                                    {percentage.toFixed(1)}% utilized
                                  </div>
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>

                      <div className="pos-limits-card-actions">
                        {isEditing ? (
                          <div className="pos-limits-card-actions-inline">
                            <button
                              onClick={() => handleSaveLimit(pos.id, editingLimit.limits)}
                              className="pos-limits-button pos-limits-button--save"
                            >
                              Save
                            </button>
                            <button
                              onClick={() => setEditingLimit(null)}
                              className="pos-limits-button pos-limits-button--cancel"
                            >
                              Cancel
                            </button>
                          </div>
                        ) : (
                          limit && (
                            <button
                              onClick={() => handleDeleteLimit(limit.id)}
                              className="pos-limits-button pos-limits-button--delete"
                            >
                              Remove Custom Limit
                            </button>
                          )
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {/* Footer */}
        <div className="pos-limits-footer">
          <p>Auto-calculated limits are based on proportional distribution by ticket volume. Custom limits override automatic calculations.</p>
        </div>
      </div>
    </div>
  );
};

export default POSLimitsManager;

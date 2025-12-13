

import React, { useEffect, useState } from 'react';
import QuotaService from '../services/QuotaService';
import './styles/QuotaControl.css';


const QuotaControl = () => {
  const [quotaData, setQuotaData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [editForm, setEditForm] = useState({});
  const [showAddForm, setShowAddForm] = useState(false);
  const [addForm, setAddForm] = useState({
    day: '',
    target: 0,
    target_a: 0,
    target_b: 0,
    target_c: 0
  });


  const [projectionData, setProjectionData] = useState([]); // eslint-disable-line -- TODO: use this variable when implementing projection feature
  const [distributionStats, setDistributionStats] = useState({});
  const [giftDistributionStats, setGiftDistributionStats] = useState({}); // eslint-disable-line -- TODO: use this variable when implementing gift distribution feature
  const [stockAlerts, setStockAlerts] = useState([]);

  useEffect(() => {
    fetchQuotaData();
    fetchDistributionStats();
  }, []);



  const fetchQuotaData = async () => {
    try {
      const data = await QuotaService.listQuotas();
      setQuotaData(data);
    } catch (err) {
      setError('Failed to load quota data');
      console.error('Error fetching quota data:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchDistributionStats = async () => {
    try {
      const stats = await QuotaService.getGiftDistributionStats();
      setDistributionStats(stats.distribution || {});
      setGiftDistributionStats(stats.giftDistribution || {});
      setStockAlerts(stats.stockAlerts || []);
    } catch (err) {
      console.error('Error fetching distribution stats:', err);
    }
  };

  const handleEdit = (quota) => {
    setEditingId(quota.id);
    setEditForm({
      target: quota.target,
      target_a: quota.target_a,
      target_b: quota.target_b,
      target_c: quota.target_c,
      actual: quota.actual,
      actual_a: quota.actual_a,
      actual_b: quota.actual_b,
      actual_c: quota.actual_c,
      status: quota.status
    });
  };

  const handleSaveEdit = async () => {
    try {
      await QuotaService.updateQuota(editingId, editForm);
      setEditingId(null);
      fetchQuotaData();
    } catch (err) {
      setError('Failed to update quota');
      console.error('Error updating quota:', err);
    }
  };

  const handleCancelEdit = () => {
    setEditingId(null);
    setEditForm({});
  };

  const handleAddQuota = async () => {
    // Basic form validation
    if (!addForm.day) {
      setError('Day is required');
      return;
    }
    
    if (addForm.target <= 0 && addForm.target_a <= 0 && addForm.target_b <= 0 && addForm.target_c <= 0) {
      setError('At least one target value (total or A/B/C) must be greater than 0');
      return;
    }

    setError(null); // Clear any previous errors
    try {
      setLoading(true);
      await QuotaService.createQuota(addForm);
      setShowAddForm(false);
      setAddForm({
        day: '',
        target: 0,
        target_a: 0,
        target_b: 0,
        target_c: 0
      });
      fetchQuotaData();
    } catch (err) {
      console.error('Error creating quota:', err);
      
      // Handle specific server-side errors
      if (err.response?.status === 403) {
        setError('You do not have permission to create quotas. Please contact your administrator.');
      } else if (err.response?.data?.error) {
        setError(err.response.data.error);
      } else if (err.response?.status === 400 && err.response?.data) {
        // Handle validation errors from Django
        const errors = Object.values(err.response.data).flat();
        setError(errors.join(', '));
      } else {
        setError('Failed to create quota. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleCarryForward = async () => {
    try {
      await QuotaService.carryForward();
      fetchQuotaData();
    } catch (err) {
      setError('Failed to carry forward');
      console.error('Error carrying forward:', err);
    }
  };

  const handleRedistribute = async () => {
    try {
      await QuotaService.redistribute();
      fetchQuotaData();
      setError(null);
    } catch (err) {
      setError('Failed to redistribute');
      console.error('Error redistributing:', err);
    }
  };

  // const handleAutoRedistribute = async () => {
  //   try {
  //     await QuotaService.autoRedistribute();
  //     fetchQuotaData();
  //     setError(null);
  //   } catch (err) {
  //     setError('Failed to auto redistribute');
  //     console.error('Error auto redistributing:', err);
  //   }
  // };

  // const fetchProjection = async () => {
  //   try {
  //     const data = await QuotaService.getCampaignProjection();
  //     setProjectionData(data);
  //     setError(null);
  //   } catch (err) {
  //     setError('Failed to fetch projection');
  //     console.error('Error fetching projection:', err);
  //   }
  // };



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
        <div className="quota-actions">
          {/* <button onClick={() => setShowAddForm(true)} className="btn-add">Add Quota</button> */}
          <button onClick={handleCarryForward} className="btn-carry">Carry Forward</button>
          <button onClick={handleRedistribute} className="btn-redistribute">Redistribute</button>
          {/* <button onClick={handleAutoRedistribute} className="btn-auto-redistribute">Auto Redistribute</button> */}
          {/* <button onClick={fetchProjection} className="btn-projection">View Projection</button> */}
        </div>
      </div>

      {showAddForm && (
        <div className="add-form">
          <h4>Add New Quota</h4>
          <div className="form-row">
            <label>Date:</label>
            <input
              type="date"
              value={addForm.day}
              onChange={(e) => setAddForm({ ...addForm, day: e.target.value })}
              placeholder="Day"
              disabled={loading}
            />
          </div>
          <div className="form-row">
            <label>Total Target:</label>
            <input
              type="number"
              value={addForm.target}
              onChange={(e) => setAddForm({ ...addForm, target: parseInt(e.target.value) })}
              placeholder="Total Target"
              min="0"
              disabled={loading}
            />
          </div>
          <div className="form-row">
            <label>Target A:</label>
            <input
              type="number"
              value={addForm.target_a}
              onChange={(e) => setAddForm({ ...addForm, target_a: parseInt(e.target.value) })}
              placeholder="Target A"
              min="0"
              disabled={loading}
            />
          </div>
          <div className="form-row">
            <label>Target B:</label>
            <input
              type="number"
              value={addForm.target_b}
              onChange={(e) => setAddForm({ ...addForm, target_b: parseInt(e.target.value) })}
              placeholder="Target B"
              min="0"
              disabled={loading}
            />
          </div>
          <div className="form-row">
            <label>Target C:</label>
            <input
              type="number"
              value={addForm.target_c}
              onChange={(e) => setAddForm({ ...addForm, target_c: parseInt(e.target.value) })}
              placeholder="Target C"
              min="0"
              disabled={loading}
            />
          </div>
          <div className="form-actions">
            <button 
              onClick={handleAddQuota} 
              className="btn-save"
              disabled={loading}
            >
              {loading ? 'Creating...' : 'Save'}
            </button>
            <button 
              onClick={() => setShowAddForm(false)} 
              className="btn-cancel"
              disabled={loading}
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Projection Data */}
      {projectionData.length > 0 && (
        <div className="px-6 py-4 border-b border-gray-200">
          <h4 className="text-base font-semibold text-gray-900 mb-4 m-0">Campaign Projection</h4>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="bg-gray-50">
                <th className="px-3 py-2 text-left font-semibold text-gray-700 border-b border-gray-200">Day</th>
                <th className="px-3 py-2 text-left font-semibold text-gray-700 border-b border-gray-200">POS</th>
                <th className="px-3 py-2 text-left font-semibold text-gray-700 border-b border-gray-200">Target</th>
                <th className="px-3 py-2 text-left font-semibold text-gray-700 border-b border-gray-200">Actual</th>
                <th className="px-3 py-2 text-left font-semibold text-gray-700 border-b border-gray-200">Status</th>
              </tr>
            </thead>
            <tbody>
              {projectionData.map((proj) => (
                <tr key={`${proj.day}-${proj.pos}`} className="hover:bg-gray-50">
                  <td className="px-3 py-2 border-b border-gray-200">{proj.day}</td>
                  <td className="px-3 py-2 border-b border-gray-200">{proj.pos}</td>
                  <td className="px-3 py-2 border-b border-gray-200">{proj.target}</td>
                  <td className="px-3 py-2 border-b border-gray-200">{proj.actual}</td>
                  <td className="px-3 py-2 border-b border-gray-200">{proj.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}




      <div className="quota-table-container">
        <table className="quota-table">
          <thead>
            <tr>
              <th>Day</th>
              <th>POS</th>
              <th>Target</th>
              <th>Target A</th>
              <th>Target B</th>
              <th>Target C</th>
              <th>Actual</th>
              <th>Actual A</th>
              <th>Actual B</th>
              <th>Actual C</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {quotaData.map((quota) => (
              <tr key={quota.id}>
                <td>{quota.day}</td>
                <td>{quota.pos || 'Global'}</td>
                {editingId === quota.id ? (
                  <>
                    <td><input type="number" value={editForm.target} onChange={(e) => setEditForm({ ...editForm, target: parseInt(e.target.value) })} /></td>
                    <td><input type="number" value={editForm.target_a} onChange={(e) => setEditForm({ ...editForm, target_a: parseInt(e.target.value) })} /></td>
                    <td><input type="number" value={editForm.target_b} onChange={(e) => setEditForm({ ...editForm, target_b: parseInt(e.target.value) })} /></td>
                    <td><input type="number" value={editForm.target_c} onChange={(e) => setEditForm({ ...editForm, target_c: parseInt(e.target.value) })} /></td>
                    <td><input type="number" value={editForm.actual} onChange={(e) => setEditForm({ ...editForm, actual: parseInt(e.target.value) })} /></td>
                    <td><input type="number" value={editForm.actual_a} onChange={(e) => setEditForm({ ...editForm, actual_a: parseInt(e.target.value) })} /></td>
                    <td><input type="number" value={editForm.actual_b} onChange={(e) => setEditForm({ ...editForm, actual_b: parseInt(e.target.value) })} /></td>
                    <td><input type="number" value={editForm.actual_c} onChange={(e) => setEditForm({ ...editForm, actual_c: parseInt(e.target.value) })} /></td>
                    <td>
                      <select value={editForm.status} onChange={(e) => setEditForm({ ...editForm, status: e.target.value })}>
                        <option value="active">Active</option>
                        <option value="completed">Completed</option>
                        <option value="adjusted">Adjusted</option>
                        <option value="closed">Closed</option>
                      </select>
                    </td>
                    <td>
                      <button onClick={handleSaveEdit} className="btn-save">Save</button>
                      <button onClick={handleCancelEdit} className="btn-cancel">Cancel</button>
                    </td>
                  </>
                ) : (
                  <>
                    <td>{quota.target}</td>
                    <td>{quota.target_a}</td>
                    <td>{quota.target_b}</td>
                    <td>{quota.target_c}</td>
                    <td>{quota.actual}</td>
                    <td>{quota.actual_a}</td>
                    <td>{quota.actual_b}</td>
                    <td>{quota.actual_c}</td>
                    <td style={{ color: getStatusColor(quota.status) }}>{quota.status}</td>
                    <td><button onClick={() => handleEdit(quota)} className="btn-edit">Edit</button></td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Gift Distribution Overview */}
      {Object.keys(distributionStats).length > 0 && (
        <div className="distribution-overview">
          <h4>Gift Distribution Across POS</h4>
          <div className="distribution-grid">
            {Object.entries(distributionStats).map(([pos, ranges]) => (
              <div key={pos} className="pos-distribution">
                <span className="pos-name">POS {pos}:</span>
                <span className="range-a">A: {ranges.A || 0}</span>
                <span className="range-b">B: {ranges.B || 0}</span>
                <span className="range-c">C: {ranges.C || 0}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Stock Alerts */}
      {stockAlerts.length > 0 && (
        <div className="stock-alerts">
          <h4>Stock Alerts</h4>
          <div className="alerts-list">
            {stockAlerts.map((alert, index) => (
              <div key={index} className={`alert alert-${alert.severity}`}>
                <strong>{alert.gift}:</strong> {alert.message}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default QuotaControl;

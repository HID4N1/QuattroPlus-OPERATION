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
    pos_id: '',
    target: 0,
    target_a: 0,
    target_b: 0,
    target_c: 0
  });
  const [selectedDay, setSelectedDay] = useState('');
  const [newTarget, setNewTarget] = useState(0);
  const [projectionData, setProjectionData] = useState([]);
  const [activePos, setActivePos] = useState([]);
  const [selectedPosIds, setSelectedPosIds] = useState([]);

  useEffect(() => {
    fetchQuotaData();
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
    try {
      await QuotaService.createQuota(addForm);
      setShowAddForm(false);
      setAddForm({
        day: '',
        pos_id: '',
        target: 0,
        target_a: 0,
        target_b: 0,
        target_c: 0
      });
      fetchQuotaData();
    } catch (err) {
      setError('Failed to create quota');
      console.error('Error creating quota:', err);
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

  const handleAutoRedistribute = async () => {
    try {
      await QuotaService.autoRedistribute();
      fetchQuotaData();
      setError(null);
    } catch (err) {
      setError('Failed to auto redistribute');
      console.error('Error auto redistributing:', err);
    }
  };

  const fetchProjection = async () => {
    try {
      const data = await QuotaService.getCampaignProjection();
      setProjectionData(data);
      setError(null);
    } catch (err) {
      setError('Failed to fetch projection');
      console.error('Error fetching projection:', err);
    }
  };

  const handleAdjustQuota = async () => {
    try {
      await QuotaService.adjustQuota(selectedDay, newTarget);
      fetchQuotaData();
      setError(null);
    } catch (err) {
      setError('Failed to adjust quota');
      console.error('Error adjusting quota:', err);
    }
  };

  const fetchActivePos = async (day) => {
    try {
      const data = await QuotaService.getActivePos(day);
      setActivePos(data);
    } catch (err) {
      console.error('Error fetching active POS:', err);
    }
  };

  const handleSetActivePos = async (day) => {
    try {
      await QuotaService.setActivePos(day, selectedPosIds);
      fetchActivePos(day);
      setError(null);
    } catch (err) {
      setError('Failed to set active POS');
      console.error('Error setting active POS:', err);
    }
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
        <div className="quota-actions">
          <button onClick={() => setShowAddForm(true)} className="btn-add">Add Quota</button>
          <button onClick={handleCarryForward} className="btn-carry">Carry Forward</button>
          <button onClick={handleRedistribute} className="btn-redistribute">Redistribute</button>
          <button onClick={handleAutoRedistribute} className="btn-auto-redistribute">Auto Redistribute</button>
          <button onClick={fetchProjection} className="btn-projection">View Projection</button>
        </div>
      </div>

      {showAddForm && (
        <div className="add-form">
          <h4>Add New Quota</h4>
          <input
            type="date"
            value={addForm.day}
            onChange={(e) => setAddForm({ ...addForm, day: e.target.value })}
            placeholder="Day"
          />
          <input
            type="number"
            value={addForm.pos_id}
            onChange={(e) => setAddForm({ ...addForm, pos_id: e.target.value })}
            placeholder="POS ID (optional)"
          />
          <input
            type="number"
            value={addForm.target}
            onChange={(e) => setAddForm({ ...addForm, target: parseInt(e.target.value) })}
            placeholder="Target"
          />
          <input
            type="number"
            value={addForm.target_a}
            onChange={(e) => setAddForm({ ...addForm, target_a: parseInt(e.target.value) })}
            placeholder="Target A"
          />
          <input
            type="number"
            value={addForm.target_b}
            onChange={(e) => setAddForm({ ...addForm, target_b: parseInt(e.target.value) })}
            placeholder="Target B"
          />
          <input
            type="number"
            value={addForm.target_c}
            onChange={(e) => setAddForm({ ...addForm, target_c: parseInt(e.target.value) })}
            placeholder="Target C"
          />
          <button onClick={handleAddQuota} className="btn-save">Save</button>
          <button onClick={() => setShowAddForm(false)} className="btn-cancel">Cancel</button>
        </div>
      )}

      {/* Adjust Quota Section */}
      <div className="adjust-form">
        <h4>Adjust Quota</h4>
        <input
          type="number"
          value={selectedDay}
          onChange={(e) => setSelectedDay(e.target.value)}
          placeholder="Day"
        />
        <input
          type="number"
          value={newTarget}
          onChange={(e) => setNewTarget(parseInt(e.target.value))}
          placeholder="New Target"
        />
        <button onClick={handleAdjustQuota} className="btn-save">Adjust</button>
      </div>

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

      {/* Active POS Management */}
      <div className="active-pos-section">
        <h4>Active POS Management</h4>
        <input
          type="number"
          value={selectedDay}
          onChange={(e) => {
            setSelectedDay(e.target.value);
            if (e.target.value) fetchActivePos(e.target.value);
          }}
          placeholder="Day"
        />
        {activePos.length > 0 && (
          <div>
            <h5>Current Active POS for Day {selectedDay}</h5>
            <ul>
              {activePos.map((pos) => (
                <li key={pos.id}>{pos.name}</li>
              ))}
            </ul>
          </div>
        )}
        <input
          type="text"
          value={selectedPosIds.join(',')}
          onChange={(e) => setSelectedPosIds(e.target.value.split(',').map(id => parseInt(id.trim())).filter(id => !isNaN(id)))}
          placeholder="POS IDs (comma separated)"
        />
        <button onClick={() => handleSetActivePos(selectedDay)} className="btn-save">Set Active POS</button>
      </div>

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
    </div>
  );
};

export default QuotaControl;

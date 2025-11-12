import React, { useState, useEffect } from 'react';
import UserServices from '../services/UserServices';
import { useAuth } from '../contexts/auth-context';
import UserModal from './UserModal';
import UserCard from './UserCard';
import { Pencil, Trash2 } from 'lucide-react';
import './styles/List.css';

const AgentList = () => {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingUser, setEditingUser] = useState(null);
  const { user: currentUser } = useAuth();

  useEffect(() => {
    fetchAgents();
  }, []);

  const fetchAgents = async () => {
    try {
      setLoading(true);
      const data = await UserServices.getAgents();
      setAgents(data);
      setError(null);
    } catch (err) {
      setError('Failed to fetch agents');
      console.error('Error fetching agents:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (agent) => {
    setEditingUser(agent);
    setModalOpen(true);
  };

  const handleDelete = async (agentId) => {
    if (window.confirm('Are you sure you want to delete this agent?')) {
      try {
        await UserServices.deleteUser(agentId);
        fetchAgents(); // Refresh the list
      } catch (err) {
        setError('Failed to delete agent');
        console.error('Error deleting agent:', err);
      }
    }
  };

  const handleModalClose = () => {
    setModalOpen(false);
    setEditingUser(null);
  };

  const handleSave = () => {
    fetchAgents(); // Refresh the list
  };

  const canEditAgent = (agent) => {
    if (currentUser?.role === 'ADMIN') return true;
    if (currentUser?.role === 'SUPERVISOR' && agent.supervisor === currentUser.id) return true;
    return false;
  };

  if (loading) {
    return (
      <div className="list-container">
        <h3 className="list-title">Agents</h3>
        <div className="list-loading">
          <div className="list-spinner"></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="list-container">
        <h3 className="list-title">Agents</h3>
        <div className="list-error">{error}</div>
      </div>
    );
  }

  const handleAddAgent = () => {
    setEditingUser(null);
    setModalOpen(true);
  };

  return (
    <div className="list-container">
      <div className="list-header">
        <h3 className="list-title">Agents</h3>
        {currentUser?.role === 'ADMIN' && (
          <button className="btn-primary" onClick={handleAddAgent}>
            Add Agent
          </button>
        )}
      </div>
      <div className="list-table-container">
        <table className="list-table">
          <thead>
            <tr>
              <th>Username</th>
              <th>Supervisor</th>
              <th>Point of Sale</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {agents.map((agent) => (
              <tr key={agent.id} className="user-row">
                <td>{agent.username}</td>
                <td>{agent.supervisor_name || 'N/A'}</td>
                <td>{agent.point_of_sale_name || 'N/A'}</td>
                <td>
                  <div className="list-actions">
                    <button
                      className="icon-btn icon-btn-edit"
                      onClick={() => handleEdit(agent)}
                      disabled={!canEditAgent(agent)}
                      title="Edit"
                    >
                      <Pencil size={16} />
                    </button>
                    <button
                      className="icon-btn icon-btn-delete"
                      onClick={() => handleDelete(agent.id)}
                      disabled={!canEditAgent(agent)}
                      title="Delete"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                  <UserCard user={agent} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {agents.length === 0 && (
          <div className="list-empty">No agents found</div>
        )}
      </div>

      <UserModal
        isOpen={modalOpen}
        onClose={handleModalClose}
        user={editingUser}
        onSave={handleSave}
        isEdit={!!editingUser}
        defaultRole="AGENT"
      />
    </div>
  );
};

export default AgentList;

import React, { useState, useEffect } from 'react';
import UserServices from '../services/UserServices';
import { useAuth } from '../contexts/auth-context';
import UserModal from './UserModal';
import UserCard from './UserCard';
import { Pencil, Trash2 } from 'lucide-react';
import './styles/List.css';

const SupervisorList = () => {
  const [supervisors, setSupervisors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingUser, setEditingUser] = useState(null);
  const { user: currentUser } = useAuth();

  useEffect(() => {
    fetchSupervisors();
  }, []);

  const fetchSupervisors = async () => {
    try {
      setLoading(true);
      const data = await UserServices.getSupervisors();
      setSupervisors(data);
      setError(null);
    } catch (err) {
      setError('Failed to fetch supervisors');
      console.error('Error fetching supervisors:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (supervisor) => {
    setEditingUser(supervisor);
    setModalOpen(true);
  };

  const handleDelete = async (supervisorId) => {
    if (window.confirm('Are you sure you want to delete this supervisor?')) {
      try {
        await UserServices.deleteUser(supervisorId);
        fetchSupervisors(); // Refresh the list
      } catch (err) {
        setError('Failed to delete supervisor');
        console.error('Error deleting supervisor:', err);
      }
    }
  };

  const handleModalClose = () => {
    setModalOpen(false);
    setEditingUser(null);
  };

  const handleSave = () => {
    fetchSupervisors(); // Refresh the list
  };

  const canEditSupervisor = () => {
    return currentUser?.role === 'ADMIN';
  };

  if (loading) {
    return (
      <div className="list-container">
        <h3 className="list-title">Supervisors</h3>
        <div className="list-loading">
          <div className="list-spinner"></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="list-container">
        <h3 className="list-title">Supervisors</h3>
        <div className="list-error">{error}</div>
      </div>
    );
  }

  const handleAddSupervisor = () => {
    setEditingUser(null);
    setModalOpen(true);
  };

  return (
    <div className="list-container">
      <div className="list-header">
        <h3 className="list-title">Supervisors</h3>
        {currentUser?.role === 'ADMIN' && (
          <button className="btn-primary" onClick={handleAddSupervisor}>
            Add Supervisor
          </button>
        )}
      </div>
      <div className="list-table-container">
        <table className="list-table">
          <thead>
            <tr>
              <th>Username</th>
              <th>Supervised POS</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {supervisors.map((supervisor) => (
              <tr key={supervisor.id} className="user-row">
                <td>{supervisor.username}</td>
                <td>{supervisor.supervised_pos_names ? supervisor.supervised_pos_names.join(', ') : 'None'}</td>
                <td>
                  <div className="list-actions">
                    <button
                      className="icon-btn icon-btn-edit"
                      onClick={() => handleEdit(supervisor)}
                      disabled={!canEditSupervisor()}
                      title="Edit"
                    >
                      <Pencil size={16} />
                    </button>
                    <button
                      className="icon-btn icon-btn-delete"
                      onClick={() => handleDelete(supervisor.id)}
                      disabled={!canEditSupervisor()}
                      title="Delete"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                  <UserCard user={supervisor} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {supervisors.length === 0 && (
          <div className="list-empty">No supervisors found</div>
        )}
      </div>

      <UserModal
        isOpen={modalOpen}
        onClose={handleModalClose}
        user={editingUser}
        onSave={handleSave}
        isEdit={!!editingUser}
        defaultRole="SUPERVISOR"
      />
    </div>
  );
};

export default SupervisorList;

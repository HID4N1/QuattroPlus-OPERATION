import React, { useState, useEffect } from 'react';
import UserServices from '../services/UserServices';
import { useAuth } from '../contexts/auth-context';
import POSModal from './POSModal';
import { Pencil, Trash2 } from 'lucide-react';
import './styles/List.css';

const POSList = () => {
  const [pointsOfSale, setPointsOfSale] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingPOS, setEditingPOS] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const { user: currentUser } = useAuth();

  useEffect(() => {
    fetchPointsOfSale();
  }, []);

  const fetchPointsOfSale = async () => {
    try {
      setLoading(true);
      const data = await UserServices.getPointsOfSale();
      setPointsOfSale(data);
      setError(null);
    } catch (err) {
      setError('Failed to fetch points of sale');
      console.error('Error fetching points of sale:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (pos) => {
    setEditingPOS(pos);
    setModalOpen(true);
  };

  const handleDelete = async (posId) => {
    if (window.confirm('Are you sure you want to delete this point of sale? This action cannot be undone.')) {
      try {
        await UserServices.deletePointOfSale(posId);
        fetchPointsOfSale(); // Refresh the list
      } catch (err) {
        setError('Failed to delete point of sale');
        console.error('Error deleting point of sale:', err);
      }
    }
  };

  const handleModalClose = () => {
    setModalOpen(false);
    setEditingPOS(null);
  };

  const handleSave = () => {
    fetchPointsOfSale(); // Refresh the list
  };

  const handleAddPOS = () => {
    setEditingPOS(null);
    setModalOpen(true);
  };

  const canManagePOS = () => {
    return currentUser?.role === 'ADMIN';
  };

  // Filter points of sale based on search term
  const filteredPOS = pointsOfSale.filter(pos => 
    pos.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    pos.address.toLowerCase().includes(searchTerm.toLowerCase()) ||
    (pos.city && pos.city.toLowerCase().includes(searchTerm.toLowerCase()))
  );

  if (loading) {
    return (
      <div className="list-container">
        <h3 className="list-title">Points of Sale</h3>
        <div className="list-loading">
          <div className="list-spinner"></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="list-container">
        <h3 className="list-title">Points of Sale</h3>
        <div className="list-error">{error}</div>
      </div>
    );
  }

  return (
    <div className="list-container">
      <div className="list-header">
        <h3 className="list-title">Points of Sale ({pointsOfSale.length})</h3>
        {canManagePOS() && (
          <button className="btn-primary" onClick={handleAddPOS}>
            Add Point of Sale
          </button>
        )}
      </div>

      {/* Search Bar */}
      <div className="list-search">
        <input
          type="text"
          placeholder="Search by name, address, or city..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="search-input"
        />
      </div>

      <div className="list-table-container">
        <table className="list-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Address</th>
              <th>City</th>
              {canManagePOS() && <th>Actions</th>}
            </tr>
          </thead>
          <tbody>
            {filteredPOS.map((pos) => (
              <tr key={pos.id} className="pos-row">
                <td className="pos-name">{pos.name}</td>
                <td className="pos-address">{pos.address}</td>
                <td className="pos-city">{pos.city || 'N/A'}</td>
                {canManagePOS() && (
                  <td>
                    <div className="list-actions">
                      <button
                        className="icon-btn icon-btn-edit"
                        onClick={() => handleEdit(pos)}
                        title="Edit"
                      >
                        <Pencil size={16} />
                      </button>
                      <button
                        className="icon-btn icon-btn-delete"
                        onClick={() => handleDelete(pos.id)}
                        title="Delete"
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
        {filteredPOS.length === 0 && (
          <div className="list-empty">
            {searchTerm ? 'No points of sale found matching your search' : 'No points of sale found'}
          </div>
        )}
      </div>

      <POSModal
        isOpen={modalOpen}
        onClose={handleModalClose}
        pos={editingPOS}
        onSave={handleSave}
        isEdit={!!editingPOS}
      />
    </div>
  );
};

export default POSList;

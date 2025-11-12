import React, { useState, useEffect } from 'react';
import UserServices from '../services/UserServices';
import { useAuth } from '../contexts/auth-context';
import './styles/UserModal.css';

const UserModal = ({ isOpen, onClose, user, onSave, isEdit, defaultRole = 'AGENT' }) => {
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    first_name: '',
    last_name: '',
    phone_number: '',
    password: '',
    role: defaultRole,
    supervisor: null,
    point_of_sale: null,
    supervised_pos: [],
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [supervisors, setSupervisors] = useState([]);
  const [pointsOfSale, setPointsOfSale] = useState([]);

  const { user: currentUser } = useAuth();

  useEffect(() => {
    if (user && isEdit) {
      setFormData({
        username: user.username || '',
        email: user.email || '',
        first_name: user.first_name || '',
        last_name: user.last_name || '',
        phone_number: user.phone_number || '',
        password: '', // Don't populate password for security
        role: user.role || 'AGENT',
        supervisor: user.supervisor || null,
        point_of_sale: user.point_of_sale || null,
        supervised_pos: user.supervised_pos || [],

      });
    } else {
      setFormData({
        username: '',
        email: '',
        first_name: '',
        last_name: '',
        phone_number: '',
        password: '',
        role: defaultRole,
        supervisor: null,
        point_of_sale: null,
        supervised_pos: [],
      });
    }
  }, [user, isEdit, isOpen, defaultRole]);

  useEffect(() => {
    const fetchData = async () => {
      if (currentUser?.role === 'ADMIN') {
        try {
          const [supervisorsData, posData] = await Promise.all([
            UserServices.getSupervisors(),
            UserServices.getPointsOfSale()
          ]);
          setSupervisors(supervisorsData);
          setPointsOfSale(posData);
        } catch (error) {
          console.error('Error fetching data:', error);
        }
      }
    };
    fetchData();
  }, [currentUser, isOpen]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const submitData = { ...formData };
      
      // Remove password if empty (for edit mode)
      if (!submitData.password || submitData.password === '') {
        delete submitData.password;
      }
      
      // Normalize empty strings to null for all nullable fields
      if (submitData.supervisor === '' || submitData.supervisor === 'null') {
        submitData.supervisor = null;
      }
      if (submitData.point_of_sale === '' || submitData.point_of_sale === 'null') {
        submitData.point_of_sale = null;
      }
      if (submitData.phone_number === '' || submitData.phone_number === 'null') {
        submitData.phone_number = null;
      }
      if (submitData.email === '' || submitData.email === 'null') {
        submitData.email = null;
      }
      
      // Convert point_of_sale to pk if it's an object
      if (submitData.point_of_sale && typeof submitData.point_of_sale === 'object') {
        submitData.point_of_sale = submitData.point_of_sale.id;
      }
      
      // Ensure SUPERVISOR and ADMIN roles cannot have a supervisor
      if (submitData.role === 'SUPERVISOR' || submitData.role === 'ADMIN') {
        submitData.supervisor = null;
      }
      
      // Ensure only SUPERVISOR roles can have supervised_pos
      if (submitData.role !== 'SUPERVISOR') {
        submitData.supervised_pos = [];
      } else {
        // Ensure supervised_pos is an array of integers
        if (Array.isArray(submitData.supervised_pos)) {
          submitData.supervised_pos = submitData.supervised_pos.map(pos => 
            typeof pos === 'object' ? pos.id : parseInt(pos)
          ).filter(id => !isNaN(id));
        } else {
          submitData.supervised_pos = [];
        }
      }

      if (isEdit && user) {
        await UserServices.updateUser(user.id, submitData);
      } else {
        await UserServices.createUser(submitData);
      }
      onSave(); // Refresh the list
      onClose();
    } catch (err) {
      console.error('Error saving user:', err);
      // Extract error message from response
      let errorMessage = 'An error occurred';
      if (err.response?.data) {
        if (typeof err.response.data === 'string') {
          errorMessage = err.response.data;
        } else if (err.response.data.detail) {
          errorMessage = err.response.data.detail;
        } else {
          // Handle field-specific errors
          const errors = Object.entries(err.response.data)
            .map(([field, messages]) => {
              const msg = Array.isArray(messages) ? messages.join(', ') : messages;
              return `${field}: ${msg}`;
            })
            .join('; ');
          errorMessage = errors || 'An error occurred';
        }
      }
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{isEdit ? 'Edit User' : 'Add User'}</h2>
          <button className="modal-close" onClick={onClose}>&times;</button>
        </div>

        <form onSubmit={handleSubmit} className="modal-form">
          <div className="form-group">
            <label htmlFor="username">Username *</label>
            <input
              type="text"
              id="username"
              name="username"
              value={formData.username}
              onChange={handleChange}
              required
              disabled={isEdit && currentUser?.role !== 'ADMIN'} // Allow ADMIN to change username in edit mode
            />
          </div>

          <div className="form-group">
            <label htmlFor="email">Email {isEdit ? '' : '*'}</label>
            <input
              type="email"
              id="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              required={!isEdit}
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="first_name">First Name</label>
              <input
                type="text"
                id="first_name"
                name="first_name"
                value={formData.first_name}
                onChange={handleChange}
              />
            </div>
            <div className="form-group">
              <label htmlFor="last_name">Last Name</label>
              <input
                type="text"
                id="last_name"
                name="last_name"
                value={formData.last_name}
                onChange={handleChange}
              />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="phone_number">Phone Number</label>
            <input
              type="tel"
              id="phone_number"
              name="phone_number"
              value={formData.phone_number}
              onChange={handleChange}
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Password {isEdit ? '(leave empty to keep current)' : '*'}</label>
            <input
              type="password"
              id="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              required={!isEdit}
            />
          </div>

          {currentUser?.role === 'ADMIN' && formData.role !== 'ADMIN' && formData.role !== 'SUPERVISOR' && (
            <>
              <div className="form-group">
                <label htmlFor="supervisor">Supervisor</label>
                <select
                  id="supervisor"
                  name="supervisor"
                  value={formData.supervisor || ''}
                  onChange={handleChange}
                >
                  <option value="">No Supervisor</option>
                  {supervisors.map(supervisor => (
                    <option key={supervisor.id} value={supervisor.id}>
                      {supervisor.username}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="point_of_sale">Point of Sale</label>
                <select
                  id="point_of_sale"
                  name="point_of_sale"
                  value={formData.point_of_sale || ''}
                  onChange={handleChange}
                >
                  <option value="">No Point of Sale</option>
                  {pointsOfSale.map(pos => (
                    <option key={pos.id} value={pos.id}>
                      {pos.name}
                    </option>
                  ))}
                </select>
                {isEdit && formData.point_of_sale && (
                  <p>Current Point of Sale: {typeof formData.point_of_sale === 'object' ? formData.point_of_sale.name : 'Loading...'}</p>
                )}
              </div>
            </>
          )}

          {currentUser?.role === 'ADMIN' && formData.role === 'SUPERVISOR' && (
            <>
              <div className="form-group">
                <label htmlFor="supervised_pos">Supervised Points of Sale</label>
                <select
                  id="supervised_pos"
                  name="supervised_pos"
                  multiple
                  value={formData.supervised_pos || []}
                  onChange={(e) => {
                    const selectedOptions = Array.from(e.target.selectedOptions, option => parseInt(option.value));
                    setFormData(prev => ({
                      ...prev,
                      supervised_pos: selectedOptions
                    }));
                  }}
                >
                  {pointsOfSale.map(pos => (
                    <option key={pos.id} value={pos.id}>
                      {pos.name}
                    </option>
                  ))}
                </select>
                {isEdit && formData.supervised_pos && formData.supervised_pos.length > 0 && (
                  <p>Current Supervised POS: {formData.supervised_pos_names ? formData.supervised_pos_names.join(', ') : 'Loading...'}</p>
                )}
              </div>


            </>
          )}

          <div className="form-group">
            <label htmlFor="role">Role *</label>
            <select
              id="role"
              name="role"
              value={formData.role}
              onChange={handleChange}
              required
              disabled={isEdit} // Don't allow role changes in edit mode
            >
              <option value="AGENT">Agent</option>
              <option value="SUPERVISOR">Supervisor</option>
              <option value="ADMIN">Admin</option>
            </select>
          </div>

          {error && <div className="modal-error">{error}</div>}

          <div className="modal-actions">
            <button type="button" onClick={onClose} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={loading} className="btn-primary">
              {loading ? 'Saving...' : 'Save'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default UserModal;

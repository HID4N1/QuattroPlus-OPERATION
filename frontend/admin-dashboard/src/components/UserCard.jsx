import React from 'react';
import './styles/UserCard.css';

const UserCard = ({ user }) => {
  if (!user) return null;

  return (
    <div className="user-card">
      <div className="user-card-header">
        <h4>{user.username}</h4>
        <span className="user-role">{user.role}</span>
      </div>
      <div className="user-card-body">
        {user.phone_number && (
          <div className="user-detail">
            <strong>Phone:</strong> {user.phone_number}
          </div>
        )}
        {user.plain_password && (
          <div className="user-detail">
            <strong>Password:</strong> {user.plain_password}
          </div>
        )}
        {user.supervisor_name && (
          <div className="user-detail">
            <strong>Supervisor:</strong> {user.supervisor_name}
          </div>
        )}
        {user.point_of_sale_name && (
          <div className="user-detail">
            <strong>Point of Sale:</strong> {user.point_of_sale_name}
          </div>
        )}
        {user.agents_count !== undefined && (
          <div className="user-detail">
            <strong>Agents Count:</strong> {user.agents_count}
          </div>
        )}
        {user.supervised_pos_names && user.supervised_pos_names.length > 0 && (
          <div className="user-detail">
            <strong>Supervised POS:</strong> {user.supervised_pos_names.join(', ')}
          </div>
        )}
        {user.agents_list && user.agents_list.length > 0 && (
          <div className="user-detail">
            <strong>Agents:</strong> {user.agents_list.map(a => a.username).join(', ')}
          </div>
        )}
      </div>
    </div>
  );
};

export default UserCard;

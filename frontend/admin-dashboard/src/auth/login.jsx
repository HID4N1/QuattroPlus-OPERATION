import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/auth-context';
import { useNavigate, useLocation } from 'react-router-dom';
import quatroImg from '../assets/images/loginImg.jpg';
import './login.css';

const Login = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [postLogin, setPostLogin] = useState(false);
  const [userRole, setUserRole] = useState('');
  const { login, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogin = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');

    const result = await login(username, password);

    if (result.success) {
      setPostLogin(true);
      setUserRole(result.role ? result.role.toLowerCase() : 'admin');
    } else {
      setError(result.error || 'Login failed');
    }

    setIsLoading(false);
  };

  useEffect(() => {
    if (postLogin && user) {
      navigate(`/${userRole}/dashboard`);
    }
  }, [postLogin, user, userRole, navigate]);

  return (
    <div className="login-page">
      <div className="login-container">
        <div className="login-left">
          <h1 className="logo">Bienvenue sur QuattroPlus – Analytic Dashboard</h1>
          <p>Sign in to access your management and analytics workspace.</p>

          <form onSubmit={handleLogin}>
            <div className="form-group">
              <input
                type="text"
                id="username"
                placeholder=" "
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
              />
              <label htmlFor="username">Username</label>
            </div>

            <div className="form-group">
              <input
                type="password"
                id="password"
                placeholder=" "
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <label htmlFor="password">Password</label>
            </div>

            <div className="options">
              <label className="remember-me">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                />
                Remember me
              </label>
            </div>

            {error && <div className="error">{error}</div>}

            <button
              type="submit"
              className="btn"
              disabled={isLoading}
            >
              {isLoading ? <div className="loading"></div> : "Login"}
            </button>
          </form>
        </div>

        <div className="login-right">
          <div className="glow" style={{ top: '20%', left: '10%' }}></div>
          <div className="glow" style={{ bottom: '30%', right: '15%' }}></div>
          <img src={quatroImg} alt="Espace professionnel" />
        </div>
      </div>
    </div>
  );
};

export default Login;

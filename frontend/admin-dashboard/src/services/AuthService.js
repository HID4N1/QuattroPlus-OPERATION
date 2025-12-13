
import axios from 'axios';



const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000/api';
const API_TIMEOUT = parseInt(process.env.REACT_APP_API_TIMEOUT) || 30000;
const SESSION_TIMEOUT = parseInt(process.env.REACT_APP_SESSION_TIMEOUT) || 3600000;


class AuthService {
    constructor() {

        this.client = axios.create({
            baseURL: API_BASE_URL,
            timeout: API_TIMEOUT,
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest',
            },
        });

        // Set up interceptor to add token to requests
        this.client.interceptors.request.use(
            (config) => {
                const token = localStorage.getItem('access_token');
                if (token) {
                    config.headers.Authorization = `Bearer ${token}`;
                }
                return config;
            },
            (error) => {
                return Promise.reject(error);
            }
        );

        // Set up interceptor to handle token refresh
        this.client.interceptors.response.use(
            (response) => response,
            async (error) => {
                if (error.response?.status === 401) {
                    // Token expired, try to refresh
                    const refreshToken = localStorage.getItem('refresh_token');
                    if (refreshToken) {
                        try {
                            const refreshResponse = await this.client.post('/auth/refresh/', {
                                refresh: refreshToken,
                              });                              
                            const newAccessToken = refreshResponse.data.access;
                            localStorage.setItem('access_token', newAccessToken);
                            error.config.headers.Authorization = `Bearer ${newAccessToken}`;
                            return this.client.request(error.config);
                        } catch (refreshError) {
                            // Refresh failed, logout
                            this.logout();
                            window.location.href = '/';
                        }
                    } else {
                        // No refresh token, logout
                        this.logout();
                        window.location.href = '/';
                    }
                }
                return Promise.reject(error);
            }
        );
    }

    async login(credentials) {
        try {
          const response = await this.client.post('/auth/login/', credentials);
          const { access, refresh, role } = response.data;
          localStorage.setItem('access_token', access);
          localStorage.setItem('refresh_token', refresh);
          return { ...response.data, role };
        } catch (error) {
          console.error('Login error:', error);
          throw error;
        }
      }
      
    async logout() {
        try {
            await this.client.post('auth/logout/');
        } catch (error) {

        }
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
    }
    async getCurrentUser() {
        const token = localStorage.getItem('access_token');
        if (token) {
            try {
                const response = await this.client.get('auth/profile/');
                return response.data;
            } catch (error) {
                console.error('Error fetching user profile:', error);
                return null;
            }
        }
        return null;
    }


    isAuthenticated() {
        return !!localStorage.getItem('access_token');
    }

    // Check if session has expired
    isSessionExpired() {
        const lastActivity = localStorage.getItem('last_activity');
        if (!lastActivity) return false;
        
        const now = Date.now();
        const sessionStart = parseInt(lastActivity);
        
        return (now - sessionStart) > SESSION_TIMEOUT;
    }

    // Update last activity timestamp
    updateActivity() {
        localStorage.setItem('last_activity', Date.now().toString());
    }

    // Initialize session management
    initSessionManagement() {
        this.updateActivity();
        
        // Update activity on user interactions
        ['mousedown', 'mousemove', 'keypress', 'scroll', 'touchstart'].forEach(event => {
            document.addEventListener(event, () => this.updateActivity(), true);
        });

        // Check session expiry periodically
        setInterval(() => {
            if (this.isSessionExpired() && this.isAuthenticated()) {
                this.logout();
                window.location.href = '/login?expired=true';
            }
        }, 60000); // Check every minute
    }
}

const authService = new AuthService();

export default authService;

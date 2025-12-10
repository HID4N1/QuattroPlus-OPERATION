
import axios from 'axios';


const API_BASE_URL = (process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000/api') + '/';
const API_TIMEOUT = parseInt(process.env.REACT_APP_API_TIMEOUT) || 30000;

class UserServices {

  constructor() {
    this.api = axios.create({
      baseURL: API_BASE_URL,
      timeout: API_TIMEOUT,
      headers: {
        'Content-Type': 'application/json',
        'X-Requested-With': 'XMLHttpRequest',
      },
    });

    // Add request interceptor to include auth token
    this.api.interceptors.request.use(
      (config) => {
        const token = localStorage.getItem('access_token');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Add response interceptor to handle token refresh
    this.api.interceptors.response.use(
      (response) => response,
      async (error) => {
        if (error.response?.status === 401 && !error.config._retry) {
          error.config._retry = true;
          try {
            const refreshToken = localStorage.getItem('refresh_token');
            if (refreshToken) {
              const refreshResponse = await axios.post(`${API_BASE_URL}auth/refresh/`, {
                refresh: refreshToken
              });
              const newAccessToken = refreshResponse.data.access;
              localStorage.setItem('access_token', newAccessToken);
              error.config.headers.Authorization = `Bearer ${newAccessToken}`;
              return this.api(error.config);
            }
          } catch (refreshError) {
            console.error('Token refresh failed:', refreshError);
            // Redirect to login if refresh fails
            window.location.href = '/';
          }
        }
        return Promise.reject(error);
      }
    );
  }

  // Get all supervisors (admin only)
  async getSupervisors() {
    try {
      const response = await this.api.get('/users/supervisors/');
      return response.data;
    } catch (error) {
      console.error('Error fetching supervisors:', error);
      throw error;
    }
  }

  // Get all agents (admin and supervisors)
  async getAgents() {
    try {
      const response = await this.api.get('/users/agents/');
      return response.data;
    } catch (error) {
      console.error('Error fetching agents:', error);
      throw error;
    }
  }

  // Get all users (admin only)
  async getAllUsers() {
    try {
      const response = await this.api.get('/users/');
      return response.data;
    } catch (error) {
      console.error('Error fetching users:', error);
      throw error;
    }
  }

  // Create a new user
  async createUser(userData) {
    try {
      const response = await this.api.post('/users/', userData);
      return response.data;
    } catch (error) {
      console.error('Error creating user:', error);
      throw error;
    }
  }

  // Update a user
  async updateUser(userId, userData) {
    try {
      const response = await this.api.put(`/users/${userId}/`, userData);
      return response.data;
    } catch (error) {
      console.error('Error updating user:', error);
      throw error;
    }
  }

  // Delete a user
  async deleteUser(userId) {
    try {
      const response = await this.api.delete(`/users/${userId}/`);
      return response.data;
    } catch (error) {
      console.error('Error deleting user:', error);
      throw error;
    }
  }

  // Get all points of sale
  async getPointsOfSale() {
    try {
      const response = await this.api.get('/points-of-sale/');
      return response.data;
    } catch (error) {
      console.error('Error fetching points of sale:', error);
      throw error;
    }
  }

  // Create a new point of sale
  async createPointOfSale(posData) {
    try {
      const response = await this.api.post('/points-of-sale/', posData);
      return response.data;
    } catch (error) {
      console.error('Error creating point of sale:', error);
      throw error;
    }
  }

  // Update a point of sale
  async updatePointOfSale(posId, posData) {
    try {
      const response = await this.api.put(`/points-of-sale/${posId}/`, posData);
      return response.data;
    } catch (error) {
      console.error('Error updating point of sale:', error);
      throw error;
    }
  }

  // Delete a point of sale
  async deletePointOfSale(posId) {
    try {
      const response = await this.api.delete(`/points-of-sale/${posId}/`);
      return response.data;
    } catch (error) {
      console.error('Error deleting point of sale:', error);
      throw error;
    }
  }
}

const userServices = new UserServices();

export default userServices;

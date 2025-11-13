import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/quotas/';

class QuotaService {
    constructor() {
        this.client = axios.create({
            baseURL: API_BASE_URL,
            headers: {
                'Content-Type': 'application/json',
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

        // Set up interceptor to handle 401 errors
        this.client.interceptors.response.use(
            (response) => response,
            (error) => {
                if (error.response?.status === 401) {
                    // Token expired or invalid, logout user
                    localStorage.removeItem('access_token');
                    localStorage.removeItem('refresh_token');
                    window.location.href = '/';
                }
                return Promise.reject(error);
            }
        );
    }

    async getCurrentStatus(posId = null) {
        try {
            const params = posId ? { pos: posId } : {};
            const response = await this.client.get('current-status/', { params });
            return response.data;
        } catch (error) {
            console.error('Error fetching quota current status:', error);
            throw error;
        }
    }
}

const quotaService = new QuotaService();

export default quotaService;

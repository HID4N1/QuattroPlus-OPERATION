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

    async listQuotas() {
        try {
            const response = await this.client.get('list-quotas/');
            return response.data;
        } catch (error) {
            console.error('Error fetching quotas:', error);
            throw error;
        }
    }

    async createQuota(quotaData) {
        try {
            const data = { ...quotaData };
            if (data.day && data.day instanceof Date) {
                data.day = data.day.toISOString().split('T')[0];
            }
            // Remove pos_id if present
            delete data.pos_id;
            const response = await this.client.post('create-quota/', data);
            return response.data;
        } catch (error) {
            console.error('Error creating quota:', error);
            throw error;
        }
    }

    async updateQuota(quotaId, quotaData) {
        try {
            const response = await this.client.patch(`update/${quotaId}/`, quotaData);
            return response.data;
        } catch (error) {
            console.error('Error updating quota:', error);
            throw error;
        }
    }

    async carryForward() {
        try {
            const response = await this.client.post('carry-forward/');
            return response.data;
        } catch (error) {
            console.error('Error carrying forward:', error);
            throw error;
        }
    }

    async redistribute() {
        try {
            const response = await this.client.post('redistribute/');
            return response.data;
        } catch (error) {
            console.error('Error redistributing:', error);
            throw error;
        }
    }

    async getCampaignProjection() {
        try {
            const response = await this.client.get('campaign-projection/');
            return response.data;
        } catch (error) {
            console.error('Error fetching campaign projection:', error);
            throw error;
        }
    }

    async adjustQuota(day, newTarget) {
        try {
            const data = { target: newTarget };
            const response = await this.client.patch(`day/${day}/adjust/`, data);
            return response.data;
        } catch (error) {
            console.error('Error adjusting quota:', error);
            throw error;
        }
    }

    async autoRedistribute() {
        try {
            const response = await this.client.post('auto-redistribute/');
            return response.data;
        } catch (error) {
            console.error('Error auto redistributing:', error);
            throw error;
        }
    }

    async getDistribution(day) {
        try {
            const dayStr = day instanceof Date ? day.toISOString().split('T')[0] : day;
            const response = await this.client.get(`day/${dayStr}/distribution/`);
            return response.data;
        } catch (error) {
            console.error('Error fetching distribution:', error);
            throw error;
        }
    }

    async getActivePos(day) {
        try {
            const dayStr = day instanceof Date ? day.toISOString().split('T')[0] : day;
            const response = await this.client.get(`active-pos/${dayStr}/`);
            return response.data;
        } catch (error) {
            console.error('Error fetching active POS:', error);
            throw error;
        }
    }

    async setActivePos(day, posIds) {
        try {
            const dayStr = day instanceof Date ? day.toISOString().split('T')[0] : day;
            const response = await this.client.post(`active-pos/${dayStr}/`, { pos_ids: posIds });
            return response.data;
        } catch (error) {
            console.error('Error setting active POS:', error);
            throw error;
        }
    }
}

const quotaService = new QuotaService();

export default quotaService;

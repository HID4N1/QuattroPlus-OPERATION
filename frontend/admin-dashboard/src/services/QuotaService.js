
import axios from 'axios';


const API_BASE_URL = process.env.REACT_APP_API_URL;
const API_TIMEOUT = parseInt(process.env.REACT_APP_API_TIMEOUT) || 30000;

class QuotaService {
    constructor() {
        this.client = axios.create({
            baseURL: API_BASE_URL + '/quotas/',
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
            // Handle both old and new response formats
            if (response.data.success !== undefined) {
                return response.data.data || [];
            }
            return response.data;
        } catch (error) {
            console.error('Error fetching quota current status:', error);
            throw error;
        }
    }


    async listQuotas() {
        try {
            const response = await this.client.get('list-quotas/');
            // Handle both old and new response formats
            if (response.data.success !== undefined) {
                return response.data.data || [];
            }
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

    // POS Limits methods

    async getPosLimits(day) {
        try {
            const response = await this.client.get('pos-limits/', { params: { day } });
            // Handle both old and new response formats
            if (response.data.success !== undefined) {
                return response.data.data || [];
            }
            return response.data;
        } catch (error) {
            console.error('Error fetching POS limits:', error);
            throw error;
        }
    }

    async createPosLimit(limitData) {
        try {
            const response = await this.client.post('pos-limits-create/', limitData);
            return response.data;
        } catch (error) {
            console.error('Error creating POS limit:', error);
            throw error;
        }
    }

    async updatePosLimit(limitId, limitData) {
        try {
            const response = await this.client.put(`pos-limits/${limitId}/`, limitData);
            return response.data;
        } catch (error) {
            console.error('Error updating POS limit:', error);
            throw error;
        }
    }

    async deletePosLimit(limitId) {
        try {
            const response = await this.client.delete(`pos-limits/${limitId}/`);
            return response.data;
        } catch (error) {
            console.error('Error deleting POS limit:', error);
            throw error;
        }
    }


    async getPosCalculatedLimits(day) {
        try {
            const response = await this.client.get('pos-calculated-limits/', { params: { day } });
            
            // Check if response contains an error
            if (response.data.error_code) {
                // Return the error data structure for frontend handling
                return response.data;
            }
            
            return response.data;
        } catch (error) {
            console.warn('Error fetching calculated limits:', error);
            // Return structured error for frontend handling
            if (error.response?.data) {
                return error.response.data;
            }
            throw error;
        }
    }

    async getPosCurrentWinners(day, posId) {
        try {
            const response = await this.client.get('pos-current-winners/', { 
                params: { day, pos: posId } 
            });
            return response.data;
        } catch (error) {
            console.error('Error fetching current winners:', error);
            throw error;
        }
    }

    async syncPosLimits() {
        try {
            const response = await this.client.post('sync-pos-limits/');
            return response.data;
        } catch (error) {
            console.error('Error syncing POS limits:', error);
            throw error;
        }
    }


    async redistributeDayLimits(day) {
        try {
            const response = await this.client.post('redistribute-day-limits/', { day });
            return response.data;
        } catch (error) {
            console.error('Error redistributing day limits:', error);
            throw error;
        }
    }

    async getGiftDistributionStats() {
        try {
            const response = await this.client.get('gift-distribution-stats/');
            // Handle both old and new response formats
            if (response.data.success !== undefined) {
                return response.data.data || {
                    distribution: {},
                    giftDistribution: {},
                    stockAlerts: []
                };
            }
            return response.data;
        } catch (error) {
            console.error('Error fetching gift distribution stats:', error);
            // Return safe defaults instead of throwing
            return {
                distribution: {},
                giftDistribution: {},
                stockAlerts: []
            };
        }
    }

    async healthCheck() {
        try {
            const response = await this.client.get('health-check/');
            return response.data;
        } catch (error) {
            console.error('Error performing health check:', error);
            throw error;
        }
    }

    async cleanupOrphanedLimits() {
        try {
            const response = await this.client.post('cleanup-orphaned-limits/');
            return response.data;
        } catch (error) {
            console.error('Error cleaning up orphaned limits:', error);
            throw error;
        }
    }
}

const quotaService = new QuotaService();

export default quotaService;

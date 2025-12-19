
import axios from 'axios';


const API_BASE_URL = process.env.REACT_APP_API_URL;
const API_TIMEOUT = parseInt(process.env.REACT_APP_API_TIMEOUT) || 30000;

class AnalyticsService {
    constructor() {
        this.client = axios.create({
            baseURL: API_BASE_URL + '/analytics/',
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

    async getWinnersPerPOS() {
        try {
            const response = await this.client.get('winners-per-pos/');
            return response.data;
        } catch (error) {
            console.error('Error fetching winners per POS:', error);
            throw error;
        }
    }

    async getWinnersPerRange() {
        try {
            const response = await this.client.get('winners-per-range/');
            return response.data;
        } catch (error) {
            console.error('Error fetching winners per range:', error);
            throw error;
        }
    }

    async getWinnersPerDay() {
        try {
            const response = await this.client.get('winners-per-day/');
            return response.data;
        } catch (error) {
            console.error('Error fetching winners per day:', error);
            throw error;
        }
    }

    async getPOSStatistics() {
        try {
            const response = await this.client.get('pos-statistics/');
            return response.data;
        } catch (error) {
            console.error('Error fetching POS statistics:', error);
            throw error;
        }
    }

    async getTotalPlays() {
        try {
            const response = await this.client.get('total-plays/');
            return response.data;
        } catch (error) {
            console.error('Error fetching total plays:', error);
            throw error;
        }
    }

    async getGiftClaims() {
        try {
            const response = await this.client.get('gift-claims/');
            return response.data;
        } catch (error) {
            console.error('Error fetching gift claims:', error);
            throw error;
        }
    }

    async getGiftStockLevels() {
        try {
            const response = await this.client.get('gift-stock-levels/');
            return response.data;
        } catch (error) {
            console.error('Error fetching gift stock levels:', error);
            throw error;
        }
    }

    async getGiftStockHistory() {
        try {
            const response = await this.client.get('gift-stock-history/');
            return response.data;
        } catch (error) {
            console.error('Error fetching gift stock history:', error);
            throw error;
        }
    }

    async getGiftStatistics() {
        try {
            const response = await this.client.get('gift-statistics/');
            return response.data;
        } catch (error) {
            console.error('Error fetching gift statistics:', error);
            throw error;
        }
    }



    async downloadDailyReport(date = null) {
        try {
            let endpoint = 'report/';
            if (date) {
                endpoint = `report/${date}/`;
            }
            
            const response = await this.client.get(endpoint, {
                responseType: 'blob', // Important for file downloads
            });
            
            // Create a URL for the blob and trigger download
            const blobUrl = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = blobUrl;
            const fileName = date ? `daily_report_${date}.xlsx` : `daily_report_${new Date().toISOString().split('T')[0]}.xlsx`;
            link.setAttribute('download', fileName);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(blobUrl);
        } catch (error) {
            console.error('Error downloading daily report:', error);
            throw error;
        }
    }

    async getAllStatistics() {
        try {
            const [winnersPerPOS, winnersPerRange, winnersPerDay, posStatistics, totalPlays, giftClaims, giftStockLevels, giftStockHistory, giftStatistics] = await Promise.all([
                this.getWinnersPerPOS(),
                this.getWinnersPerRange(),
                this.getWinnersPerDay(),
                this.getPOSStatistics(),
                this.getTotalPlays(),
                this.getGiftClaims(),
                this.getGiftStockLevels(),
                this.getGiftStockHistory(),
                this.getGiftStatistics()
            ]);
            return {
                winnersPerPOS,
                winnersPerRange,
                winnersPerDay,
                posStatistics,
                totalPlays,
                giftClaims,
                giftStockLevels,
                giftStockHistory,
                giftStatistics
            };
        } catch (error) {
            console.error('Error fetching all statistics:', error);
            throw error;
        }
    }
}

const analyticsService = new AnalyticsService();

export default analyticsService;

import axios from 'axios';
import * as SecureStore from 'expo-secure-store';

//const API_BASE_URL = 'http://192.168.100.82:8000/api';  //Oty MY
//const API_BASE_URL = 'http://20.50.10.217:8000/api';  //Emsi
const API_BASE_URL = 'http://192.168.100.163:8000/api';  //cafe passage
// const API_BASE_URL = 'http://192.168.1.116:8000/api';  //cafe kandy

export const GameService = {
  async createTicket(ticketNumber: string, agentId: string, numbers: number[], stake: number) {
    try {
      const token = await SecureStore.getItemAsync('access_token');
      if (!token) {
        throw new Error('No access token found');
      }

      const response = await axios.post(`${API_BASE_URL}/games/tickets/`, {
        external_ticket_number: ticketNumber,
        numbers: numbers,
        stake: stake,
      }, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      });

      return response.data;  // Should include id
    } catch (error: any) {
      if (error.response && error.response.data && error.response.data.error) {
        throw new Error(error.response.data.error);
      } else {
        throw new Error('Create ticket failed. Please try again.');
      }
    }
  },

  async playTicket(ticketId: number) {
    try {
      const token = await SecureStore.getItemAsync('access_token');
      if (!token) {
        throw new Error('No access token found');
      }

      const response = await axios.post(`${API_BASE_URL}/games/tickets/${ticketId}/play/`, {}, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      });

      return response.data;
    } catch (error: any) {
      if (error.response && error.response.data && error.response.data.error) {
        throw new Error(error.response.data.error);
      } else {
        throw new Error('Play ticket failed. Please try again.');
      }
    }
  },
};

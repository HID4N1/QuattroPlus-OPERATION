import axios from 'axios';
import * as SecureStore from 'expo-secure-store';
import { API_BASE_URL, API_BASE_URL_WEB } from './config';
import { Platform } from 'react-native';


export const AuthService = {
  async login(username: string, password: string) {
    try {
      const baseUrl = API_BASE_URL;
      const response = await axios.post(`${baseUrl}/auth/login/`, {
        username,
        password,
      });

      // Store tokens securely
      await SecureStore.setItemAsync('access_token', response.data.access);
      await SecureStore.setItemAsync('refresh_token', response.data.refresh);
      await SecureStore.setItemAsync('user_role', response.data.role);

      return { success: true, role: response.data.role };
    } catch (error: any) {
      if (error.response && error.response.data && error.response.data.error) {
        throw new Error(error.response.data.error);
      } else {
        throw new Error('Login failed. Please try again.');
      }
    }
  },

  async getProfile() {
    try {
      const token = await SecureStore.getItemAsync('access_token');
      if (!token) {
        throw new Error('No access token found');
      }

      const baseUrl = API_BASE_URL;
      const response = await axios.get(`${baseUrl}/auth/profile/`, {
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
        throw new Error('Failed to fetch profile. Please try again.');
      }
    }
  },

  async logout() {
    try {
      // Clear stored tokens
      await SecureStore.deleteItemAsync('access_token');
      await SecureStore.deleteItemAsync('refresh_token');
      await SecureStore.deleteItemAsync('user_role');
      return { success: true };
    } catch (error: any) {
      throw new Error('Logout failed. Please try again.');
    }
  },

};

import axios from 'axios';
import * as SecureStore from 'expo-secure-store';

//const API_BASE_URL = 'http://192.168.100.82:8000/api';  //Oty MY
//const API_BASE_URL = 'http://20.50.10.217:8000/api';  //Emsi
const API_BASE_URL = 'http://192.168.100.163:8000/api';  //cafe passage
//const API_BASE_URL = 'http://192.168.1.116:8000/api';  //cafe kandy


export const AuthService = {
  async login(username: string, password: string) {
    try {
      const response = await axios.post(`${API_BASE_URL}/auth/login/`, {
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
};

import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  StyleSheet,
  ScrollView,
  Alert,
} from 'react-native';
import NextButton from '../components/NextButton';
import { styles } from './Login.styles';
import { AuthService } from '../services/AuthService';
import { router } from 'expo-router';

export default function LoginScreen() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleContinue = async () => {
    const user = username.trim();
    const pwd = password.trim();
    if (!user) {
      setError("Please enter your username.");
      return;
    }
    if (!pwd) {
      setError('Please enter your password.');
      return;
    }
    if (pwd.length < 4) {
      setError('Password must be at least 4 characters.');
      return;
    }
    setError(null);
    setLoading(true);

    try {
      const result = await AuthService.login(user, pwd);
      if (result.success) {
        // Navigate to InfoScreen after successful login
        router.push('/screens/InfoScreen');
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={{ flex: 1, backgroundColor: '#F9FAFB' }}>
      <ScrollView
        keyboardShouldPersistTaps="always"
        contentContainerStyle={{ padding: 20, paddingBottom: 120 }}
        showsVerticalScrollIndicator={false}
      >
        <View style={{ marginTop: 60, alignItems: 'center' }}>
          <Text style={styles.headerTitle}>Login</Text>
          <Text style={{ color: '#6B7280', marginTop: 6 }}>Enter your username and password</Text>
        </View>

        <View style={[styles.card, { marginTop: 20 }]}>
          <Text style={styles.label}>Username</Text>
          <View style={styles.inputRow}>
            <TextInput
              value={username}
              onChangeText={setUsername}
              placeholder="Enter username"
              placeholderTextColor="#9CA3AF"
              style={styles.input}
              returnKeyType="done"
              autoCapitalize="none"
            />
          </View>

          <Text style={[styles.label, { marginTop: 16 }]}>Password</Text>
          <View style={styles.inputRow}>
            <TextInput
              value={password}
              onChangeText={setPassword}
              placeholder="Enter password"
              placeholderTextColor="#9CA3AF"
              style={styles.input}
              returnKeyType="done"
              secureTextEntry
              autoCapitalize="none"
            />
          </View>
          {error && (
            <Text style={{ color: '#DC2626', marginTop: 10, fontWeight: '600' }}>{error}</Text>
          )}

          <View style={{ marginTop: 20 }}>
            <NextButton title={loading ? "Logging in..." : "LogIn"} onPress={handleContinue} color="green" disabled={loading} />
          </View>
        </View>
      </ScrollView>
    </View>
  );
}

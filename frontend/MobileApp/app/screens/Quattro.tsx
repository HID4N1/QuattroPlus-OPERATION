import React, { useState, useRef, useEffect } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, Alert, Animated, Easing } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { router, useLocalSearchParams } from 'expo-router';
import { GameService } from '../services/GameService';

export default function Quattro() {
  const { ticketNumber, agentId, price } = useLocalSearchParams<{ ticketNumber?: string; agentId?: string; price?: string }>();
  const [numbers, setNumbers] = useState<string[]>(['', '', '', '']);

  // Animations
  const fade = useRef(new Animated.Value(0)).current;
  const slide = useRef(new Animated.Value(24)).current;
  const inputAnim = useRef(new Animated.Value(1)).current;
  const buttonPulse = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    Animated.parallel([
      Animated.timing(fade, { toValue: 1, duration: 450, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
      Animated.timing(slide, { toValue: 0, duration: 450, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
    ]).start();
  }, []);

  const isValid = numbers.every(num => num !== '');

  useEffect(() => {
    buttonPulse.stopAnimation();
    buttonPulse.setValue(1);
    if (isValid) {
      Animated.loop(
        Animated.sequence([
          Animated.timing(buttonPulse, { toValue: 1.04, duration: 700, easing: Easing.inOut(Easing.quad), useNativeDriver: true }),
          Animated.timing(buttonPulse, { toValue: 1.0, duration: 700, easing: Easing.inOut(Easing.quad), useNativeDriver: true }),
        ])
      ).start();
    }
  }, [isValid]);

  useEffect(() => {
    inputAnim.stopAnimation();
    inputAnim.setValue(0.94);
    Animated.spring(inputAnim, { toValue: 1, useNativeDriver: true, speed: 18, bounciness: 8 }).start();
  }, [numbers]);

  const handleNumberChange = (index: number, value: string) => {
    if (value === '' || (/^[0-9]$/.test(value))) {
      const newNumbers = [...numbers];
      newNumbers[index] = value;
      setNumbers(newNumbers);
    }
  };

  const autoFill = () => {
    const randomNumbers = Array.from({ length: 4 }, () => Math.floor(Math.random() * 10).toString());
    setNumbers(randomNumbers);
  };

  const handleNext = async () => {
    if (!isValid) {
      Alert.alert('Erreur', 'Veuillez entrer tous les 4 chiffres.');
      return;
    }

    try {
      // Create ticket in backend
      const stake = parseFloat(price || '0');
      const response = await GameService.createTicket(ticketNumber || '', agentId || '', numbers.map(n => parseInt(n)), stake);
      const ticketId = response.id;

      // Navigate to Game screen with params including ticketId
      router.push({
        pathname: '/screens/Game',
        params: {
          ticketNumber: ticketNumber || '',
          agentId: agentId || '',
          numbers: JSON.stringify(numbers.map(n => parseInt(n))),
          ticketId: ticketId.toString(),
        },
      });
    } catch (error: any) {
      Alert.alert('Erreur', error.message || 'Erreur lors de la création du ticket.');
    }
  };

  return (
    <LinearGradient colors={["#0EA5E9", "#0EA5E9", "#10B981", "#0B1220"]} start={{ x: 0.2, y: 0 }} end={{ x: 0.8, y: 1 }} style={StyleSheet.absoluteFillObject}>
      <View style={styles.container}>
        <TouchableOpacity style={styles.backButton} onPress={() => router.back()}>
          <Text style={styles.backText}>← Retour</Text>
        </TouchableOpacity>
        <Animated.View style={[styles.header, { opacity: fade, transform: [{ translateY: slide }] }]}>
          <Text style={styles.title}>Entrez les 4 chiffres</Text>
          <Text style={styles.subtitle}>Ticket: {ticketNumber} | Prix: {price} MAD | Agent: {agentId}</Text>
        </Animated.View>
        <Animated.View style={[styles.inputsContainer, { transform: [{ scale: inputAnim }] }]}>
          {numbers.map((num, index) => (
            <TextInput
              key={index}
              style={styles.input}
              value={num}
              onChangeText={(value) => handleNumberChange(index, value)}
              keyboardType="numeric"
              maxLength={1}
              placeholder="0-9"
            />
          ))}
        </Animated.View>
        <TouchableOpacity style={styles.autoFillButton} onPress={autoFill}>
          <Text style={styles.autoFillText}>Remplir automatiquement</Text>
        </TouchableOpacity>
        <Animated.View style={{ transform: [{ scale: buttonPulse }] }}>
          <TouchableOpacity
            style={[styles.nextButton, !isValid && styles.disabledButton]}
            onPress={handleNext}
            disabled={!isValid}
          >
            <Text style={styles.nextText}>Continuer ➡️</Text>
          </TouchableOpacity>
        </Animated.View>
      </View>
    </LinearGradient>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  backButton: {
    position: 'absolute',
    top: 50,
    left: 20,
    padding: 10,
    backgroundColor: 'rgba(255,255,255,0.2)',
    borderRadius: 8,
  },
  backText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  header: {
    alignItems: 'center',
    marginBottom: 30,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 10,
    color: '#fff',
  },
  subtitle: {
    fontSize: 16,
    marginBottom: 10,
    color: '#fff',
    textAlign: 'center',
  },
  inputsContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    width: '80%',
    marginBottom: 30,
  },
  input: {
    width: 50,
    height: 50,
    borderWidth: 2,
    borderColor: '#fff',
    borderRadius: 8,
    textAlign: 'center',
    fontSize: 24,
    backgroundColor: 'rgba(255,255,255,0.9)',
    color: '#000',
  },
  autoFillButton: {
    backgroundColor: '#007bff',
    padding: 15,
    borderRadius: 8,
    marginBottom: 20,
  },
  autoFillText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  nextButton: {
    backgroundColor: '#28a745',
    padding: 15,
    borderRadius: 8,
    width: '80%',
    alignItems: 'center',
  },
  disabledButton: {
    backgroundColor: '#ccc',
  },
  nextText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: 'bold',
  },
});

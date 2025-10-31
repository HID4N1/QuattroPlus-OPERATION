import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, TextInput, Alert, Keyboard, TouchableWithoutFeedback } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { useLocalSearchParams, router } from 'expo-router';
import WinningAnimation from '../components/WinningAnimation';
import { GameService } from '../services/GameService';

export default function Result() {
  const { ticketNumber, agentId, numbers, result, hasWon, luckyCombo, gift, ticketId } = useLocalSearchParams<{
    ticketNumber?: string;
    agentId?: string;
    numbers?: string;
    result?: string;
    hasWon?: string;
    luckyCombo?: string;
    gift?: string;
    ticketId?: string;
  }>();

  const chosenNumbers = numbers ? JSON.parse(numbers) : [];
  const winnerNumbers = result ? JSON.parse(result) : [];
  const isWinner = hasWon === 'true';
  const [phoneNumber, setPhoneNumber] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleFinish = async () => {
    if (!phoneNumber.trim()) {
      Alert.alert('Erreur', 'Veuillez entrer un numéro de téléphone.');
      return;
    }

    // Moroccan phone validation: starts with 05, 06, or 07, total 10 digits
    const phoneRegex = /^0[567]\d{8}$/;
    if (!phoneRegex.test(phoneNumber.trim())) {
      Alert.alert('Erreur', 'Veuillez entrer un numéro de téléphone marocain valide (10 chiffres, commençant par 05, 06 ou 07).');
      return;
    }

    if (!ticketId) {
      Alert.alert('Erreur', 'ID du ticket manquant.');
      return;
    }

    setIsSubmitting(true);
    try {
      await GameService.updateTicket(parseInt(ticketId), phoneNumber.trim());
      Alert.alert('Succès', 'Numéro de téléphone enregistré avec succès !', [
        { text: 'OK', onPress: () => router.push('/screens/InfoScreen') }
      ]);
    } catch (error: any) {
      Alert.alert('Erreur', error.message || 'Erreur lors de la mise à jour.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const isPhoneValid = /^0[567]\d{8}$/.test(phoneNumber.trim());

  return (
    <TouchableWithoutFeedback onPress={Keyboard.dismiss}>
      <LinearGradient colors={["#003366", "#000000"]} start={{ x: 0.1, y: 0 }} end={{ x: 0.9, y: 1 }} style={styles.container}>
        {isWinner && <WinningAnimation />}
        {/* <TouchableOpacity accessibilityRole="button" accessibilityLabel="Retour" onPress={() => router.back()} style={styles.backBtn}>
          <Text style={styles.backText}>← Retour</Text>
        </TouchableOpacity> */}
        <View style={styles.panel}>
          <Text style={styles.title}>🎰 Résultats du Tirage</Text>

          <View style={styles.infoRow}>
            <Text style={styles.label}>Numéro du Ticket:</Text>
            <Text style={styles.value}>{ticketNumber}</Text>
          </View>

          <View style={styles.infoRow}>
            <Text style={styles.label}>Agent:</Text>
            <Text style={styles.value}>{agentId}</Text>
          </View>

          <View style={styles.infoRow}>
            <Text style={styles.label}>Vos Numéros:</Text>
            <View style={styles.numbersContainer}>
              {chosenNumbers.map((num: number, i: number) => (
                <Text key={i} style={styles.number}>{num}</Text>
              ))}
            </View>
          </View>

          <View style={styles.infoRow}>
            <Text style={styles.label}>Numéros Gagnants:</Text>
            <View style={styles.numbersContainer}>
              {winnerNumbers.map((num: number, i: number) => (
                <Text key={i} style={styles.number}>{num}</Text>
              ))}
            </View>
          </View>

          <View style={styles.resultRow}>
            {isWinner ? (
              <>
                <Text style={styles.winMessage}>🎉 Félicitations ! Vous êtes un gagnant ! 🎉</Text>
                <Text style={styles.giftLabel}>Votre Cadeau:</Text>
                <Text style={styles.giftValue}>{gift || 'Porte-clés'}</Text>
              </>
            ) : (
              <Text style={styles.loseMessage}>😔 Dommage ! Vous n'avez pas gagné cette fois. 😔</Text>
            )}
          </View>

          <View style={styles.phoneRow}>
            <Text style={styles.phoneLabel}>Participe au tombola</Text>
            <TextInput
              style={styles.phoneInput}
              placeholder="ex: 0612345678"
              value={phoneNumber}
              onChangeText={setPhoneNumber}
              keyboardType="phone-pad"
              maxLength={10}
            />
          </View>

          <View style={styles.finishRow}>
            <TouchableOpacity
              style={[styles.finishButton, (!isPhoneValid || isSubmitting) && styles.disabledButton]}
              onPress={handleFinish}
              disabled={!isPhoneValid || isSubmitting}
            >
              <Text style={styles.finishText}>{isSubmitting ? 'Envoi...' : 'Terminer et recommencer'}</Text>
            </TouchableOpacity>
          </View>
        </View>
      </LinearGradient>
    </TouchableWithoutFeedback>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  backBtn: {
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
  panel: {
    width: '100%',
    backgroundColor: 'rgba(255,255,255,0.95)',
    borderRadius: 16,
    padding: 20,
    shadowColor: '#000',
    shadowOpacity: 0.1,
    shadowRadius: 10,
    shadowOffset: { width: 0, height: 4 },
    elevation: 5,
  },
  title: {
    fontSize: 24,
    color: '#003366',
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 20,
  },
  infoRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 15,
  },
  label: {
    fontSize: 16,
    color: '#666',
    fontWeight: 'bold',
  },
  value: {
    fontSize: 16,
    color: '#003366',
    fontWeight: 'bold',
  },
  numbersContainer: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
  },
  number: {
    fontSize: 18,
    color: '#003366',
    fontWeight: 'bold',
    marginHorizontal: 5,
    padding: 5,
    backgroundColor: 'rgba(0, 51, 102, 0.1)',
    borderRadius: 5,
  },
  resultRow: {
    alignItems: 'center',
    marginTop: 20,
  },
  winMessage: {
    fontSize: 18,
    color: '#28a745',
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 10,
  },
  loseMessage: {
    fontSize: 18,
    color: '#dc3545',
    fontWeight: 'bold',
    textAlign: 'center',
  },
  giftLabel: {
    fontSize: 16,
    color: '#666',
    fontWeight: 'bold',
    marginBottom: 5,
  },
  giftValue: {
    fontSize: 20,
    color: '#003366',
    fontWeight: 'bold',
  },
  phoneRow: {
    alignItems: 'center',
    marginTop: 20,
  },
  phoneLabel: {
    fontSize: 18,
    color: '#003366',
    fontWeight: 'bold',
    marginBottom: 10,
  },
  phoneInput: {
    width: '80%',
    height: 50,
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 8,
    paddingHorizontal: 15,
    fontSize: 16,
    backgroundColor: '#fff',
    marginBottom: 10,
  },
  finishRow: {
    marginTop: 20,
    alignItems: 'center',
  },
  finishButton: {
    backgroundColor: '#28a745',
    padding: 15,
    borderRadius: 8,
    width: '80%',
    alignItems: 'center',
  },
  disabledButton: {
    backgroundColor: '#6c757d',
  },
  finishText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: 'bold',
  },
});

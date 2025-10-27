import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
  },
  bgDecorWrap: {
    position: 'absolute',
    left: 0,
    right: 0,
    top: 0,
    bottom: 0,
  },
  sparkle: {
    position: 'absolute',
    borderRadius: 9999,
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
  backBtn: {
    position: 'absolute',
    top: 70,
    left: 10,
    padding: 10,
    backgroundColor: 'rgba(255,255,255,0.2)',
    borderRadius: 8,
  },
  backText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  title: {
    fontSize: 24,
    color: '#003366',
    fontWeight: 'bold',
    textAlign: 'center',
    marginBottom: 10,
  },
  instruction: {
    fontSize: 16,
    color: '#666',
    textAlign: 'center',
    marginBottom: 20,
  },
  reelsRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    marginBottom: 20,
  },
  reelWindow: {
    height: 180,
    backgroundColor: '#000',
    borderRadius: 8,
    overflow: 'hidden',
    marginHorizontal: 5,
  },
  reelGrad: {
    position: 'absolute',
    left: 0,
    right: 0,
    top: 0,
    bottom: 0,
  },
  digitCell: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  digitText: {
    fontSize: 36,
    color: '#fff',
    fontWeight: 'bold',
  },
  reelSep: {
    width: 30,
  },
  progressWrap: {
    marginBottom: 20,
  },
  progressFill: {
    height: 6,
    backgroundColor: '#0EA5E9',
    borderRadius: 3,
  },
  orangeBtn: {
    // for NeonButton
  },
  winningRow: {
    alignItems: 'center',
    marginTop: 20,
  },
  winningLabel: {
    fontSize: 18,
    color: '#003366',
    fontWeight: 'bold',
    marginBottom: 10,
  },
  winningNumbers: {
    flexDirection: 'row',
    justifyContent: 'center',
  },
  winningNumber: {
    fontSize: 32,
    color: '#003366',
    fontWeight: 'bold',
    marginHorizontal: 10,
    padding: 10,
    backgroundColor: 'rgba(0, 51, 102, 0.1)',
    borderRadius: 8,
  },
});

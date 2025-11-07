import React from 'react';
import { TouchableOpacity, Text, Alert } from 'react-native';
import * as ImagePicker from 'expo-image-picker';
import OcrService from '../services/OcrService';
import type { TicketData } from '../services/OcrService';

interface OcrButtonProps {
  onDataExtracted: (data: TicketData) => void;
  style?: any;
  title?: string;
}

const OcrButton: React.FC<OcrButtonProps> = ({ onDataExtracted, style, title = 'Scan Ticket' }) => {
  const pickImage = async () => {
    // Request camera permissions
    const { status } = await ImagePicker.requestCameraPermissionsAsync();
    if (status !== 'granted') {
      Alert.alert('Permission needed', 'Camera permissions are required to scan the ticket.');
      return;
    }

    // Launch camera
    const result = await ImagePicker.launchCameraAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsEditing: true,
      aspect: [4, 3],
      quality: 1,
    });

    if (!result.canceled) {
      try {
        const imageUri = result.assets[0].uri;
        const parsedData = await OcrService.processTicketImage(imageUri);
        onDataExtracted(parsedData);
        Alert.alert('Success', 'Ticket data extracted successfully!');
      } catch (error) {
        // Extract the detailed error message
        let errorMessage = 'Failed to process the ticket image. Please try again.';
        if (error instanceof Error) {
          errorMessage = error.message;
        }
        Alert.alert('Error', errorMessage);
        console.error(error);
      }
    }
  };

  return (
    <TouchableOpacity onPress={pickImage} style={style}>
      <Text>{title}</Text>
    </TouchableOpacity>
  );
};

export default OcrButton;

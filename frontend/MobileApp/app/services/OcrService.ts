import MLKitOCR from 'react-native-mlkit-ocr';

interface TicketData {
  trns: string | null;
  montant: string | null;
  dateTime: string | null;
  crc: string | null;
  detaillant: string | null;
}

class OcrService {
  /**
   * Extracts text from an image URI using ML Kit OCR.
   * @param {string} imageUri - The URI of the image to process.
   * @returns {Promise<string>} - The extracted text.
   */
  static async extractTextFromImage(imageUri: string): Promise<string> {
    try {
      const result = await MLKitOCR.detectFromUri(imageUri);
      // Combine all text from blocks
      const extractedText = result.map(block => block.text).join(' ');
      return extractedText;
    } catch (error) {
      console.error('OCR Error:', error);
      throw new Error('Failed to extract text from image');
    }
  }

  /**
   * Parses the extracted text to find specific ticket information.
   * @param {string} text - The extracted text from the ticket image.
   * @returns {TicketData} - Parsed data: { trns, montant, dateTime, crc, detaillant }
   */
  static parseTicketData(text: string): TicketData {
    const data: TicketData = {
      trns: null,
      montant: null,
      dateTime: null,
      crc: null,
      detaillant: null,
    };

    // Normalize text for easier matching
    const normalizedText = text.replace(/\s+/g, ' ').toUpperCase();

    // Regex patterns for extraction
    const trnsPattern = /TRNS\s*[:\-]?\s*([A-Z0-9]+)/i;
    const montantPattern = /MONTANT\s*A\s*PAYER\s*[:\-]?\s*([\d.,]+)/i;
    const dateTimePattern = /(\d{2}\/\d{2}\/\d{4})\s+(\d{2}:\d{2})/;
    const crcPattern = /CRC\s*[:\-]?\s*([A-Z0-9]+)/i;
    const detaillantPattern = /DETAILLANT\s*[:\-]?\s*([A-Z\s]+)/i;

    // Extract TRNS
    const trnsMatch = normalizedText.match(trnsPattern);
    if (trnsMatch) {
      data.trns = trnsMatch[1].trim();
    }

    // Extract Montant a payer
    const montantMatch = normalizedText.match(montantPattern);
    if (montantMatch) {
      data.montant = montantMatch[1].replace(',', '.');
    }

    // Extract Date and Time
    const dateTimeMatch = normalizedText.match(dateTimePattern);
    if (dateTimeMatch) {
      data.dateTime = `${dateTimeMatch[1]} ${dateTimeMatch[2]}`;
    }

    // Extract CRC
    const crcMatch = normalizedText.match(crcPattern);
    if (crcMatch) {
      data.crc = crcMatch[1].trim();
    }

    // Extract Detaillant
    const detaillantMatch = normalizedText.match(detaillantPattern);
    if (detaillantMatch) {
      data.detaillant = detaillantMatch[1].trim();
    }

    return data;
  }

  /**
   * Processes an image URI to extract and parse ticket data.
   * @param {string} imageUri - The URI of the ticket image.
   * @returns {Promise<TicketData>} - Parsed ticket data.
   */
  static async processTicketImage(imageUri: string): Promise<TicketData> {
    try {
      const extractedText = await this.extractTextFromImage(imageUri);
      const parsedData = this.parseTicketData(extractedText);
      return parsedData;
    } catch (error) {
      console.error('Error processing ticket image:', error);
      throw error;
    }
  }
}

export default OcrService;
export type { TicketData };

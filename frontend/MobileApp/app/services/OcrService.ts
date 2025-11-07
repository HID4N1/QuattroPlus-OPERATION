// Import the legacy API to maintain compatibility
import * as FileSystem from 'expo-file-system/legacy';


interface TicketData {
  trns: string | null;
  montant: string | null;
  dateTime: string | null;
  crc: string | null;
  detaillant: string | null;
}

class OcrService {
  // OCR.space API endpoint - free tier
  private static readonly OCR_API_URL = 'https://api.ocr.space/parse/image';
  // Free API key for OCR.space - this is a public key for the free tier
  private static readonly OCR_API_KEY = 'K81844132388957';
  
  /**
   * Extracts text from an image URI using OCR.space API (free tier).
   * @param {string} imageUri - The URI of the image to process.
   * @returns {Promise<string>} - The extracted text.
   */
  static async extractTextFromImage(imageUri: string): Promise<string> {
    try {
      // Convert image to base64 using the legacy API
      // Note: For future updates, consider migrating to the new File/Directory classes
      const base64Image = await FileSystem.readAsStringAsync(imageUri, {
        encoding: 'base64',
      });
      
      // Create form data for the API request
      const formData = new FormData();
      formData.append('base64Image', `data:image/jpeg;base64,${base64Image}`);
      formData.append('language', 'fre'); 
      formData.append('isOverlayRequired', 'false');
      formData.append('filetype', 'jpg');
      formData.append('detectOrientation', 'true');
      formData.append('OCREngine', '2'); 
      
      // Call OCR.space API
      const response = await fetch(this.OCR_API_URL, {
        method: 'POST',
        headers: {
          'apikey': this.OCR_API_KEY,
        },
        body: formData,
      });
      
      const data = await response.json();
      
      // Check if the API returned an error
      if (!data.IsErroredOnProcessing && data.ParsedResults && data.ParsedResults.length > 0) {
        return data.ParsedResults[0].ParsedText;
      } else {
        const errorMessage = data.ErrorMessage || 'Unknown API error';
        console.error('OCR API Error:', errorMessage);
        throw new Error(`Failed to extract text from image: OCR API error - ${errorMessage}`);
      }
    } catch (error) {
      console.error('OCR Error:', error);
      
      // Provide more specific error information based on error type
      let errorMessage = 'Failed to extract text from image';
      
      if (error instanceof TypeError) {
        errorMessage += `: Network or parsing error - ${error.message}`;
      } else if (error instanceof Error) {
        // If it's already our custom error with details, don't modify it
        if (error.message.startsWith('Failed to extract text from image:')) {
          throw error;
        }
        errorMessage += `: ${error.message}`;
      } else if (typeof error === 'string') {
        errorMessage += `: ${error}`;
      } else {
        errorMessage += ': Unknown error occurred';
      }
      
      throw new Error(errorMessage);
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
    console.log('Normalized OCR Text:', normalizedText);

    // Improved regex patterns based on the sample ticket
    const trnsPattern = /TRNS\s*[:\-]?\s*([A-Z0-9]+)/i;
    const montantPattern = /MONTANT\s*[AÀ]\s*PAYER\s*[:\-]?\s*([\d.,]+)/i;
    const dateTimePattern = /(\d{2}\/\d{2}\/\d{4})\s+(\d{2}[:.]\d{2}(?:[:.]\d{2})?)/;
    const crcPattern = /CRC\s*[:\-]?\s*([A-Z0-9]+)/i;
    const detaillantPattern = /D[EÉ]TAILLANT\s*[:\-]?\s*([A-Z0-9]+)/i;
    
    // Alternative patterns for backup matching
    const altMontantPattern = /MISE\s*[:\-]?\s*([\d.,]+)/i;
    const altDateTimePattern = /TIRAGE\s+DU\s+(\d{2}\/\d{2}\/\d{4})\s+HEURE\s*[:\-]?\s*(\d{2}:\d{2})/i;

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


import os
import re
from google.cloud import vision
from google.oauth2 import service_account

def extract_ticket_data(image_path):
    """
    Extract ticket data from image using Google Vision OCR.
    Returns dict with TRNS, Stake, CRC, Detaillant.
    """
    try:
        # Set up credentials
        credentials_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'quattroplusocr-66996ead7293.json')
        credentials = service_account.Credentials.from_service_account_file(credentials_path)

        # Initialize Vision client
        client = vision.ImageAnnotatorClient(credentials=credentials)

        # Read image
        with open(image_path, 'rb') as image_file:
            content = image_file.read()

        image = vision.Image(content=content)

        # Perform OCR
        response = client.text_detection(image=image)
        texts = response.text_annotations

        if not texts:
            raise ValueError("No text detected in image")

        # Get full text
        full_text = texts[0].description
        print(f"OCR Full Text: {full_text}")  # For debugging

        # Extract fields using regex patterns
        extracted_data = {}

        # TRNS pattern (external ticket number) - alphanumeric, up to 33 chars
        trns_match = re.search(r'TRNS[:\s]*([A-Z0-9\-]{1,33})', full_text, re.IGNORECASE)
        if trns_match:
            extracted_data['external_ticket_number'] = trns_match.group(1).strip()

        # Stake pattern - handle "MISE", "Mise", with comma or period decimal, optional DH
        stake_match = re.search(r'(?:MISE|Mise)[:\s]*([0-9]+(?:[.,][0-9]{1,2})?)(?:\s*DH)?', full_text, re.IGNORECASE)
        if stake_match:
            stake_value = stake_match.group(1).replace(',', '.')  # Convert comma to period for float
            extracted_data['stake'] = float(stake_value)

        # CRC pattern - FIXED: Use capitalized 'CRC' to match Ticket model
        crc_match = re.search(r'CRC[:\s]*([A-Z0-9]+)', full_text, re.IGNORECASE)
        if crc_match:
            extracted_data['CRC'] = crc_match.group(1).strip()[:64]

        # Detaillant pattern - FIXED: Use capitalized 'Detaillant' to match Ticket model
        detaillant_match = re.search(r'(?:Detaillant|Détaillant|detaillant|détaillant)[:\s]*([^\n\r]+)', full_text, re.IGNORECASE)
        if detaillant_match:
            extracted_data['Detaillant'] = detaillant_match.group(1).strip()[:100]

        return extracted_data

    except Exception as e:
        raise ValueError(f"OCR processing failed: {str(e)}")


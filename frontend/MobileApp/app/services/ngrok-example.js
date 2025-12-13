import ngrok from '@expo/ngrok';

/**
 * Example of how to use @expo/ngrok in your Expo application
 * This library is for programmatic use within your React Native/Expo app
 */

export class NgrokService {
  constructor() {
    this.tunnelUrl = null;
  }

  /**
   * Start ngrok tunnel for your local development server
   * @param {Object} options - Configuration options
   * @param {string} options.port - Port to tunnel (default: 3000)
   * @param {string} options.protocol - Protocol (default: 'http')
   * @param {string} options.authtoken - Your ngrok auth token (optional)
   */
  async startTunnel(options = {}) {
    try {
      const {
        port = 3000,
        protocol = 'http',
        authtoken = null
      } = options;

      // Set auth token if provided
      if (authtoken) {
        await ngrok.authtoken(authtoken);
      }

      // Connect to ngrok
      this.tunnelUrl = await ngrok.connect({
        proto: protocol,
        addr: port,
        name: 'expo-dev-server'
      });

      console.log('Ngrok tunnel started:', this.tunnelUrl);
      return this.tunnelUrl;

    } catch (error) {
      console.error('Error starting ngrok tunnel:', error);
      throw error;
    }
  }

  /**
   * Stop the ngrok tunnel
   */
  async stopTunnel() {
    try {
      if (this.tunnelUrl) {
        await ngrok.disconnect(this.tunnelUrl);
        console.log('Ngrok tunnel stopped');
        this.tunnelUrl = null;
      }
    } catch (error) {
      console.error('Error stopping ngrok tunnel:', error);
      throw error;
    }
  }

  /**
   * Get current tunnel URL
   */
  getTunnelUrl() {
    return this.tunnelUrl;
  }

  /**
   * Kill all ngrok processes
   */
  async killNgrok() {
    try {
      await ngrok.kill();
      this.tunnelUrl = null;
      console.log('Ngrok processes killed');
    } catch (error) {
      console.error('Error killing ngrok processes:', error);
      throw error;
    }
  }
}

// Example usage in a React component
export const exampleUsage = `
import { NgrokService } from './app/services/ngrok-example';

const ngrokService = new NgrokService();

// In your component or service
const startDevTunnel = async () => {
  try {
    const tunnelUrl = await ngrokService.startTunnel({
      port: 3000, // Your Expo dev server port
      protocol: 'http',
      authtoken: 'YOUR_NGROK_AUTH_TOKEN' // Optional
    });
    
    console.log('Tunnel URL:', tunnelUrl);
    // Use this URL for webhooks, testing, etc.
  } catch (error) {
    console.error('Failed to start tunnel:', error);
  }
};

// Don't forget to cleanup when done
const stopTunnel = async () => {
  await ngrokService.stopTunnel();
};
`;

// Export singleton instance
export const ngrokService = new NgrokService();

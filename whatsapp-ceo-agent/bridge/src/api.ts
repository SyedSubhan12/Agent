import axios, { AxiosInstance } from 'axios';
import { WhatsAppMessage, AgentResponse } from './types';

export class AgentClient {
  private client: AxiosInstance;
  private apiKey: string;

  constructor(baseUrl: string, apiKey: string) {
    this.apiKey = apiKey;
    this.client = axios.create({
      baseURL: baseUrl,
      timeout: 180000, // 3 minutes — Gemini + ChromaDB can be slow
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': apiKey,
      },
    });
  }

  async sendMessage(message: WhatsAppMessage): Promise<AgentResponse> {
    try {
      const response = await this.client.post<AgentResponse>('/agent/message', {
        from_: message.from,
        body: message.body,
        timestamp: message.timestamp,
        isGroup: message.isGroup,
        pushName: message.pushName,
        messageId: message.id,
      });

      return response.data;
    } catch (error) {
      if (axios.isAxiosError(error)) {
        console.error('Agent API error:', error.response?.data || error.message);
        throw new Error(`Agent API failed: ${error.response?.data?.detail || error.message}`);
      }
      throw error;
    }
  }

  async approveMessage(messageId: string, approved: boolean): Promise<void> {
    try {
      await this.client.post('/agent/approve', {
        messageId,
        approved,
      });
    } catch (error) {
      console.error('Failed to approve message:', error);
      throw error;
    }
  }

  async healthCheck(): Promise<boolean> {
    try {
      const response = await this.client.get('/health');
      return response.status === 200;
    } catch {
      return false;
    }
  }
}

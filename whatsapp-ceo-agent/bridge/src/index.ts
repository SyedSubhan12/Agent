import express, { Request, Response } from 'express';
import { AgentClient } from './api';
import { WhatsAppClient } from './whatsapp';
import { HealthStatus } from './types';

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(express.json());

// Initialize clients
const agentClient = new AgentClient(
  process.env.AGENT_API_URL || 'http://localhost:8000',
  process.env.AGENT_API_KEY || 'change-this-to-a-secure-key'
);

const whatsappClient = new WhatsAppClient(agentClient);

// Health check endpoint
app.get('/health', (_req: Request, res: Response<HealthStatus>) => {
  const status: HealthStatus = {
    status: whatsappClient.getStatus().connected ? 'connected' : 'disconnected',
    qrReady: false,
    uptime: process.uptime(),
  };
  res.json(status);
});

// Admin endpoint: approve pending message
app.post('/admin/approve/:messageId', async (req: Request, res: Response) => {
  const { messageId } = req.params;
  const { approved } = req.body;

  try {
    await agentClient.approveMessage(messageId, approved);
    res.json({ success: true });
  } catch (error) {
    res.status(500).json({ error: 'Failed to process approval' });
  }
});

// Start server
app.listen(PORT, async () => {
  console.log(`WhatsApp Bridge running on port ${PORT}`);

  // Connect to WhatsApp
  try {
    await whatsappClient.connect();
  } catch (error) {
    console.error('Failed to connect to WhatsApp:', error);
  }
});

// Graceful shutdown
process.on('SIGINT', async () => {
  console.log('Shutting down...');
  await whatsappClient.disconnect();
  process.exit(0);
});

process.on('SIGTERM', async () => {
  console.log('Shutting down...');
  await whatsappClient.disconnect();
  process.exit(0);
});

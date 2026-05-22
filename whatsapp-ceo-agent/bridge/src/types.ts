export interface WhatsAppMessage {
  from: string;
  body: string;
  timestamp: number;
  isGroup: boolean;
  pushName?: string;
  id?: string;
}

export interface AgentResponse {
  reply: string;
  requiresApproval?: boolean;
  confidence?: number;
}

export interface HealthStatus {
  status: 'connected' | 'disconnected' | 'connecting';
  qrReady: boolean;
  lastMessage?: string;
  uptime: number;
}

import makeWASocket, {
  DisconnectReason,
  fetchLatestBaileysVersion,
  useMultiFileAuthState,
  WAMessage,
  isJidBroadcast,
  jidNormalizedUser,
} from '@whiskeysockets/baileys';
import { Boom } from '@hapi/boom';
import pino from 'pino';
import qrcode from 'qrcode-terminal';
import axios from 'axios';
import { AgentClient } from './api';
import { WhatsAppMessage } from './types';

const logger = pino({ level: 'info' });

// Environment config for notifications
const TELEGRAM_BOT_TOKEN = process.env.ESCALATION_TELEGRAM_BOT_TOKEN || '';
const TELEGRAM_CHAT_ID = process.env.ESCALATION_TELEGRAM_CHAT_ID || '';

export class WhatsAppClient {
  private socket: ReturnType<typeof makeWASocket> | null = null;
  private agentClient: AgentClient;
  private qrRetried = 0;
  private maxQrRetries = 5;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 15;
  private loggedProxyEnv = false;

  // Track sent message IDs to avoid processing our own replies
  private sentMessageIds = new Set<string>();
  private readonly SENT_MESSAGE_TTL = 60_000; // 1 minute

  // Error loop detection: track consecutive errors per sender with timestamps
  private errorCounts = new Map<string, { count: number; lastError: number }>();
  private readonly MAX_CONSECUTIVE_ERRORS = 3;
  private readonly ERROR_RECOVERY_MS = 5 * 60 * 1000; // 5 minutes

  constructor(agentClient: AgentClient) {
    this.agentClient = agentClient;

    // Clean up old sent message IDs periodically
    setInterval(() => {
      this.sentMessageIds.clear();
    }, this.SENT_MESSAGE_TTL);

    // Clean up old error entries every 10 minutes
    setInterval(() => {
      this.cleanupOldErrors();
    }, 10 * 60 * 1000);
  }

  private cleanupOldErrors(): void {
    const now = Date.now();
    for (const [sender, data] of this.errorCounts.entries()) {
      if (now - data.lastError > this.ERROR_RECOVERY_MS * 2) {
        this.errorCounts.delete(sender);
      }
    }
  }

  async connect(): Promise<void> {
    const { state, saveCreds } = await useMultiFileAuthState('./session');

    const { version } = await fetchLatestBaileysVersion();

    this.socket = makeWASocket({
      printQRInTerminal: false,
      auth: state,
      version,
      logger: pino({ level: 'info' }),
      browser: ['Ubuntu', 'Chrome', '22.04.4'],
      syncFullHistory: false,
      markOnlineOnConnect: false,
    });

    this.socket.ev.on('creds.update', saveCreds);
    this.socket.ev.on('connection.update', (update) => this.handleConnectionUpdate(update));
    this.socket.ev.on('messages.upsert', async (m) => this.handleMessage(m));
  }

  private async handleConnectionUpdate(update: any): Promise<void> {
    const { connection, lastDisconnect, qr } = update;

    if (qr) {
      if (this.qrRetried >= this.maxQrRetries) {
        logger.error('Max QR retries reached. Please restart the service.');
        process.exit(1);
      }
      logger.info('Scan QR code to connect:');
      qrcode.generate(qr, { small: true });
      this.qrRetried++;
    }

    if (connection === 'close') {
      const boom = lastDisconnect?.error as Boom | undefined;
      const statusCode = boom?.output?.statusCode;
      const payload = boom?.output?.payload;
      const data = (boom as any)?.data;
      const shouldReconnect = statusCode !== DisconnectReason.loggedOut;

      if (!this.loggedProxyEnv) {
        this.loggedProxyEnv = true;
        logger.warn(
          {
            HTTP_PROXY: process.env.HTTP_PROXY,
            HTTPS_PROXY: process.env.HTTPS_PROXY,
            NO_PROXY: process.env.NO_PROXY,
            http_proxy: process.env.http_proxy,
            https_proxy: process.env.https_proxy,
            no_proxy: process.env.no_proxy,
          },
          'Proxy-related environment variables (often cause 405/captive portal issues with WhatsApp WebSocket)'
        );
      }

      logger.warn(
        {
          statusCode,
          payload,
          data,
          errorMessage: boom?.message,
          reconnectAttempts: this.reconnectAttempts,
        },
        `Connection closed due to: ${statusCode}, reconnecting: ${shouldReconnect}`
      );

      if (shouldReconnect) {
        this.reconnectAttempts++;
        if (this.reconnectAttempts > this.maxReconnectAttempts) {
          logger.error(
            {
              statusCode,
              payload,
              data,
            },
            `Max reconnect attempts reached (${this.maxReconnectAttempts}). Not reconnecting anymore.`
          );
          process.exit(1);
        }

        const baseDelayMs = 4000;
        const backoffMs = Math.min(baseDelayMs * Math.pow(1.5, this.reconnectAttempts - 1), 60000);
        setTimeout(() => this.connect(), backoffMs);
      } else {
        logger.error('Logged out. Delete session folder and restart.');
        process.exit(1);
      }
    } else if (connection === 'open') {
      logger.info('WhatsApp connected successfully!');
      this.qrRetried = 0;
      this.reconnectAttempts = 0;
      this.loggedProxyEnv = false;
    }
  }

  private async handleMessage(update: any): Promise<void> {
    const msg: WAMessage = update.messages[0];

    // Skip broadcasts, newsletters, and own messages
    if (!msg.message || isJidBroadcast(msg.key.remoteJid!)) {
      return;
    }

    // Skip newsletter channels (@newsletter JIDs)
    if (msg.key.remoteJid!.endsWith('@newsletter')) {
      logger.debug({ from: msg.key.remoteJid }, 'Skipping newsletter message');
      return;
    }

    // Skip messages we sent ourselves (prevent infinite loop)
    if (msg.key.fromMe) {
      logger.debug({ id: msg.key.id }, 'Skipping own message');
      return;
    }

    const isGroup = msg.key.remoteJid!.endsWith('@g.us');
    const from = isGroup
      ? msg.key.participant!
      : msg.key.remoteJid!;

    const messageBody = msg.message.conversation ||
      msg.message.extendedTextMessage?.text ||
      msg.message.imageMessage?.caption ||
      '';

    if (!messageBody) {
      return;
    }

    // In groups, only respond to @mentions
    if (isGroup) {
      const mentionRegex = new RegExp(`@${jidNormalizedUser(this.socket?.user?.id || '').split('@')[0]}`);
      if (!mentionRegex.test(messageBody)) {
        return;
      }
    }

    // Error loop detection: stop replying if we keep failing for this sender
    const errorData = this.errorCounts.get(from);
    const now = Date.now();
    if (errorData && errorData.count >= this.MAX_CONSECUTIVE_ERRORS) {
      // Check if enough time has passed to allow recovery
      if (now - errorData.lastError < this.ERROR_RECOVERY_MS) {
        logger.warn(
          { from, errorCount: errorData.count, timeSinceLast: now - errorData.lastError },
          'Message ignored: too many consecutive errors (recovery window active)'
        );
        return;
      } else {
        // Recovery window elapsed, reset error count
        logger.info({ from }, 'Error recovery window elapsed, allowing messages again');
        this.errorCounts.delete(from);
      }
    }

    logger.info({ from, body: messageBody }, 'Received message');

    try {
      // Typing indicator
      await this.socket?.presenceSubscribe(msg.key.remoteJid!);
      await this.socket?.sendPresenceUpdate('composing', msg.key.remoteJid!);

      const whatsappMsg: WhatsAppMessage = {
        from,
        body: messageBody,
        timestamp: typeof msg.messageTimestamp === 'number'
          ? msg.messageTimestamp
          : Number(msg.messageTimestamp?.toNumber?.() ?? msg.messageTimestamp ?? 0),
        isGroup,
        pushName: msg.pushName ?? undefined,
        id: msg.key.id ?? undefined,
      };

      const response = await this.agentClient.sendMessage(whatsappMsg);

      // Reset error count on successful response
      this.errorCounts.delete(from);

      if (response.reply && response.reply.trim()) {
        if (response.requiresApproval) {
          // Shadow mode: send to admin for approval
          await this.sendApprovalRequest(msg.key.remoteJid!, response.reply, msg.key.id!);
        } else {
          // Autonomous mode: send directly
          await this.sendReply(msg.key.remoteJid!, response.reply);
        }
      } else {
        // Gemini returned empty reply — send a friendly fallback
        logger.warn({ from }, 'Agent returned empty reply, sending fallback');
        await this.sendReply(msg.key.remoteJid!, "I received your message but I'm not sure how to respond. Could you rephrase that?");
      }

      await this.socket?.sendPresenceUpdate('paused', msg.key.remoteJid!);
    } catch (error) {
      const errorData = this.errorCounts.get(from) || { count: 0, lastError: 0 };
      errorData.count += 1;
      errorData.lastError = Date.now();
      this.errorCounts.set(from, errorData);

      logger.error({ error, from, errorCount: errorData.count }, 'Failed to process message');

      // Only send error reply if we haven't hit the limit yet
      if (errorData.count < this.MAX_CONSECUTIVE_ERRORS) {
        await this.sendReply(msg.key.remoteJid!, 'Sorry, I encountered an error processing your message. Please try again later.');
      }
    }
  }

  private async sendReply(to: string, text: string): Promise<void> {
    if (!this.socket) return;

    // Split long messages (WhatsApp limit ~65536 chars)
    const chunks = this.splitMessage(text, 4000);
    for (const chunk of chunks) {
      const result = await this.socket.sendMessage(to, { text: chunk });
      // Track our sent message IDs so we can skip them in handleMessage
      const sentId = result?.key?.id;
      if (sentId) {
        this.sentMessageIds.add(sentId);
      }
    }
  }

  private async sendApprovalRequest(to: string, reply: string, originalMessageId: string): Promise<void> {
    // In shadow mode, send the draft to the CEO for approval via Telegram
    logger.info({ to, reply, originalMessageId }, 'Approval required for reply (shadow mode)');

    if (!TELEGRAM_BOT_TOKEN || !TELEGRAM_CHAT_ID) {
      logger.warn('Telegram credentials not configured. Approval request logged but not forwarded.');
      return;
    }

    const message = `📋 *Pending Reply Approval*\n\n` +
      `👤 *From:* ${to}\n` +
      `🆔 *Message ID:* ${originalMessageId}\n\n` +
      `🤖 *Draft Reply:*\n_${reply}_\n\n` +
      `✅ Reply YES to approve: /approve_${originalMessageId}\n` +
      `❌ Reply NO to reject: /reject_${originalMessageId}`;

    try {
      await axios.post(`https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage`, {
        chat_id: TELEGRAM_CHAT_ID,
        text: message,
        parse_mode: 'Markdown',
      });
      logger.info({ originalMessageId }, 'Approval request sent to Telegram');
    } catch (error) {
      logger.error({ error }, 'Failed to send approval request to Telegram');
    }
  }

  private splitMessage(text: string, maxLength: number): string[] {
    if (text.length <= maxLength) return [text];

    const chunks: string[] = [];
    let remaining = text;

    while (remaining.length > maxLength) {
      let splitIndex = remaining.lastIndexOf('\n', maxLength);
      if (splitIndex === -1 || splitIndex < maxLength * 0.5) {
        splitIndex = remaining.lastIndexOf(' ', maxLength);
      }
      if (splitIndex === -1) splitIndex = maxLength;

      chunks.push(remaining.slice(0, splitIndex).trim());
      remaining = remaining.slice(splitIndex).trim();
    }

    if (remaining) chunks.push(remaining);
    return chunks;
  }

  async disconnect(): Promise<void> {
    if (this.socket) {
      await this.socket.end(undefined);
      this.socket = null;
    }
  }

  getStatus(): { connected: boolean } {
    return {
      connected: this.socket !== null,
    };
  }
}

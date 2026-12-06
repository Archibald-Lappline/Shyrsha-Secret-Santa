import { useCallback, useEffect, useRef, useState } from 'react';
import { api, ApiError, getAccessToken, websocketUrl } from '../api/client';
import { ChatMessage, ChatRole } from '../types';

function upsert(list: ChatMessage[], message: ChatMessage): ChatMessage[] {
  const without = list.filter((m) => m.id !== message.id);
  return [...without, message].sort((a, b) => a.createdAt.localeCompare(b.createdAt));
}

export function useChat(pairId: string | null, onError: (message: string) => void) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [connected, setConnected] = useState(false);
  const socketRef = useRef<WebSocket | null>(null);
  const roleRef = useRef<ChatRole | null>(null);
  const onErrorRef = useRef(onError);
  onErrorRef.current = onError;

  useEffect(() => {
    setMessages([]);
    setConnected(false);
    if (!pairId) return;

    let disposed = false;
    let attempt = 0;
    let retryTimer: number | undefined;

    setLoading(true);
    api
      .messages(pairId)
      .then((page) => {
        if (!disposed) setMessages(page.items);
      })
      .catch(() => undefined)
      .finally(() => {
        if (!disposed) setLoading(false);
      });
    api.markChatRead(pairId).catch(() => undefined);

    const connect = () => {
      const token = getAccessToken();
      if (!token || disposed) return;
      const socket = new WebSocket(websocketUrl(`/ws/pairs/${pairId}`));
      socketRef.current = socket;

      socket.onopen = () => socket.send(JSON.stringify({ type: 'auth', token }));

      socket.onmessage = (event) => {
        let data: any;
        try {
          data = JSON.parse(event.data);
        } catch {
          return;
        }
        if (data.type === 'ready') {
          roleRef.current = data.myRole;
          attempt = 0;
          setConnected(true);
        } else if (data.type === 'message') {
          const message = data.message as ChatMessage;
          setMessages((prev) => upsert(prev, message));
          if (!message.mine) socket.send(JSON.stringify({ type: 'read' }));
        } else if (data.type === 'read' && data.readerRole !== roleRef.current) {
          const now = new Date().toISOString();
          setMessages((prev) => prev.map((m) => (m.mine && !m.readAt ? { ...m, readAt: now } : m)));
        } else if (data.type === 'error') {
          onErrorRef.current(data.message);
        }
      };

      socket.onclose = async (event) => {
        if (socketRef.current === socket) socketRef.current = null;
        setConnected(false);
        if (disposed) return;
        if (event.code === 4401) {
          await api.markChatRead(pairId).catch(() => undefined);
        }
        retryTimer = window.setTimeout(connect, Math.min(30_000, 1000 * 2 ** attempt++));
      };
    };

    connect();
    return () => {
      disposed = true;
      window.clearTimeout(retryTimer);
      socketRef.current?.close();
      socketRef.current = null;
    };
  }, [pairId]);

  const send = useCallback(
    async (text: string): Promise<boolean> => {
      if (!pairId) return false;
      const socket = socketRef.current;
      if (socket && socket.readyState === WebSocket.OPEN && connected) {
        socket.send(JSON.stringify({ type: 'message', text }));
        return true;
      }
      try {
        const message = await api.sendMessage(pairId, text);
        setMessages((prev) => upsert(prev, message));
        return true;
      } catch (err) {
        onErrorRef.current(err instanceof ApiError ? err.message : String(err));
        return false;
      }
    },
    [pairId, connected]
  );

  return { messages, loading, connected, send };
}

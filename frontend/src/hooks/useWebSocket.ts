import { useEffect, useRef } from "react";
import { buildWsUrl } from "../configs/env";

interface UseWebSocketOptions<TMessage> {
  path: string | null;
  enabled?: boolean;
  onMessage: (data: TMessage) => void;
}

export function useWebSocket<TMessage>({
  path,
  enabled = true,
  onMessage,
}: UseWebSocketOptions<TMessage>): void {
  const callbackRef = useRef(onMessage);

  useEffect(() => {
    callbackRef.current = onMessage;
  }, [onMessage]);

  useEffect(() => {
    if (!enabled || !path) {
      return;
    }

    const ws = new WebSocket(buildWsUrl(path));
    ws.onmessage = (event: MessageEvent<string>) => {
      try {
        const parsed = JSON.parse(event.data) as TMessage;
        callbackRef.current(parsed);
      } catch {
        // Ignore malformed non-JSON frame
      }
    };

    return () => {
      ws.close();
    };
  }, [path, enabled]);
}

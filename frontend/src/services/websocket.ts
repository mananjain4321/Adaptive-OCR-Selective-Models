export type OCRStreamEvent = {
  event: string;
  job_id: string;
  seq?: number;
  page?: number;
  total_pages?: number;
  progress_percent?: number;
  text?: string;
  confidence?: number;
  processing_time?: number;
  output_language?: string;
  message?: string;
  download_url?: string;
  job?: {
    status?: string;
    progress_percent?: number;
    current_page?: number;
    total_pages?: number;
    error_message?: string;
  };
};

const wsBase = (): string => {
  const explicit = import.meta.env.VITE_WS_URL as string | undefined;
  if (explicit && explicit.trim()) {
    return explicit.trim().replace(/\/$/, "");
  }
  const protocol = window.location.protocol === "https:" ? "wss" : "ws";
  return `${protocol}://${window.location.host}`;
};

export const connectOCRWebSocket = (
  jobId: string,
  onEvent: (event: OCRStreamEvent) => void,
  onError?: (error: Event) => void,
  onClose?: () => void
): (() => void) => {
  let socket: WebSocket | null = null;
  let reconnectTimer: number | null = null;
  let closedByUser = false;

  const open = () => {
    socket = new WebSocket(`${wsBase()}/api/ws/progress/${jobId}`);
    socket.onmessage = (msg) => {
      try {
        const payload = JSON.parse(msg.data) as OCRStreamEvent;
        onEvent(payload);
      } catch {
        // ignore malformed frames
      }
    };
    socket.onerror = (err) => {
      onError?.(err);
    };
    socket.onclose = () => {
      onClose?.();
      if (!closedByUser) {
        reconnectTimer = window.setTimeout(open, 1200);
      }
    };
  };

  open();

  return () => {
    closedByUser = true;
    if (reconnectTimer !== null) {
      window.clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.close();
    }
  };
};

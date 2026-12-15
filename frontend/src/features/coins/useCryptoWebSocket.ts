
import { useEffect, useState } from "react";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

const WS_BASE_URL = API_BASE_URL
  .replace(/^http:/, "ws:")
  .replace(/^https:/, "wss:");

export interface CoinTickerInfo {
  price: number;
  change24h: number;
  pair: string;
}

export function useCryptoTickers() {
  const [tickers, setTickers] = useState<
    Record<string, CoinTickerInfo>
  >({});

  const [isConnected, setIsConnected] = useState(false);

  useEffect(() => {
    const ws = new WebSocket(`${WS_BASE_URL}/ws/prices`);

    ws.onopen = () => {
      console.log("🟢 WebSocket verbunden");
      setIsConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);

        if (
          data.type === "PRICE_UPDATE" &&
          data.symbol &&
          typeof data.price === "number"
        ) {
          setTickers((prev) => ({
            ...prev,
            [data.symbol]: {
              price: data.price,
              change24h:
                typeof data.change24h === "number"
                  ? data.change24h
                  : prev[data.symbol]?.change24h ?? 0,
              pair:
                data.pair ??
                prev[data.symbol]?.pair ??
                data.symbol,
            },
          }));
        }
      } catch (err) {
        console.error("WS Parse Error:", err);
      }
    };

    ws.onerror = (error) => {
      console.error("WebSocket Fehler:", error);
    };

    ws.onclose = () => {
      console.log("🔴 WebSocket getrennt");
      setIsConnected(false);
    };

    return () => {
      // Event-Handler entfernen, damit ein alter Socket
      // keinen React-State mehr verändert.
      ws.onopen = null;
      ws.onmessage = null;
      ws.onerror = null;
      ws.onclose = null;

      if (
        ws.readyState === WebSocket.OPEN ||
        ws.readyState === WebSocket.CONNECTING
      ) {
        ws.close();
      }
    };
  }, []);

  return {
    tickers,
    isConnected,
  };
}

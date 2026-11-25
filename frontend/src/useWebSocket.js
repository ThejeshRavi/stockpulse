import {
  useEffect,
  useRef,
  useState
} from "react";


export default function useWebSocket(onUpdate) {

  const [status, setStatus] = useState(
    "connecting"
  );

  const callbackRef = useRef(onUpdate);

  useEffect(() => {
    callbackRef.current = onUpdate;
  }, [onUpdate]);


  useEffect(() => {

    let socket = null;
    let reconnectTimer = null;
    let heartbeatTimer = null;

    let stopped = false;
    let attempts = 0;

    const protocol =
      window.location.protocol === "https:"
        ? "wss:"
        : "ws:";

    const url =
      `${protocol}//${window.location.host}/ws/stocks`;


    function connect() {

      if (stopped) return;

      setStatus("connecting");

      socket = new WebSocket(url);


      socket.onopen = () => {

        if (stopped) {
          socket.close();
          return;
        }

        attempts = 0;

        setStatus("connected");

        heartbeatTimer = setInterval(() => {

          if (
            socket.readyState === WebSocket.OPEN
          ) {
            socket.send("ping");
          }

        }, 25000);
      };


      socket.onmessage = event => {

        try {

          const message = JSON.parse(event.data);

          if (message.type === "stock_update") {

            callbackRef.current(message.data);
          }

        } catch (error) {

          console.error(
            "Invalid WebSocket message",
            error
          );
        }
      };


      socket.onerror = () => {

        socket.close();
      };


      socket.onclose = () => {

        clearInterval(heartbeatTimer);

        if (stopped) return;

        setStatus("disconnected");

        const delay = Math.min(
          1000 * 2 ** attempts,
          30000
        );

        attempts += 1;

        reconnectTimer = setTimeout(
          connect,
          delay
        );
      };
    }


    connect();


    return () => {

      stopped = true;

      clearTimeout(reconnectTimer);

      clearInterval(heartbeatTimer);

      if (socket) {
        socket.close();
      }
    };

  }, []);

  return status;
}
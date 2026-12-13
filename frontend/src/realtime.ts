import { io } from "socket.io-client";

const configuredApiUrl =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "";

export function connectRealtime(
  onBookingUpdate: (event: string, payload: any) => void,
) {
  const token = sessionStorage.getItem("fixora_access_token");

  if (!token) return () => {};

  const socket = io(
    import.meta.env.DEV ? undefined : configuredApiUrl || undefined,
    {
      path: "/socket.io",
      auth: { token },
      transports: ["websocket", "polling"],
    },
  );

  socket.on("booking:created", (payload) =>
    onBookingUpdate("booking:created", payload),
  );
  socket.on("booking:assigned", (payload) =>
    onBookingUpdate("booking:assigned", payload),
  );
  socket.on("booking:status", (payload) =>
    onBookingUpdate("booking:status", payload),
  );
  socket.on("chat:message", (payload) =>
    onBookingUpdate("chat:message", payload),
  );
  socket.on("sos:new", (payload) => onBookingUpdate("sos:new", payload));
  socket.on("sos:updated", (payload) => onBookingUpdate("sos:updated", payload));

  return () => socket.disconnect();
}

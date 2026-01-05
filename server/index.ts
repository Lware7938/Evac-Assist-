import express from "express";
import session from "express-session";
import { createServer } from "http";
import { WebSocketServer, WebSocket } from "ws";
import path from "path";
import { fileURLToPath } from "url";

// Routes
import authRoutes from "./routes/auth";
import familyRoutes from "./routes/family";
import weatherRoutes from "./routes/weather";
import evacuationRoutes from "./routes/evacuation";
import aiRoutes from "./routes/ai";
import checklistRoutes from "./routes/checklists";
import notificationRoutes from "./routes/notifications";
import { errorHandler } from "./middleware";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const server = createServer(app);
const wss = new WebSocketServer({ server, path: "/ws" });

// Middleware
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Session configuration
app.use(
  session({
    secret: process.env.SESSION_SECRET || "dev-secret-change-in-production",
    resave: false,
    saveUninitialized: false,
    cookie: {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      maxAge: 1000 * 60 * 60 * 24 * 7, // 7 days
    },
  }),
);

// API Routes
app.use("/api/auth", authRoutes);
app.use("/api/family", familyRoutes);
app.use("/api/weather", weatherRoutes);
app.use("/api/evacuation", evacuationRoutes);
app.use("/api/ai", aiRoutes);
app.use("/api/checklists", checklistRoutes);
app.use("/api/notifications", notificationRoutes);

// WebSocket connection handling
const clients = new Map<number, Set<WebSocket>>();

wss.on("connection", (ws, req) => {
  console.log("WebSocket client connected");

  ws.on("message", (message) => {
    try {
      const data = JSON.parse(message.toString());

      if (data.type === "authenticate") {
        const userId = data.userId;
        if (!clients.has(userId)) {
          clients.set(userId, new Set());
        }
        clients.get(userId)!.add(ws);
        console.log(`User ${userId} authenticated via WebSocket`);
      }

      if (data.type === "location_update") {
        // Broadcast location update to family group members
        const { userId, groupId, latitude, longitude, status } = data;
        broadcastToGroup(groupId, {
          type: "member_location_updated",
          userId,
          latitude,
          longitude,
          status,
          timestamp: new Date().toISOString(),
        });
      }

      if (data.type === "emergency_alert") {
        // Broadcast emergency alert to family group
        const { groupId, message, severity, location } = data;
        broadcastToGroup(groupId, {
          type: "emergency_alert",
          message,
          severity,
          location,
          timestamp: new Date().toISOString(),
        });
      }
    } catch (error) {
      console.error("WebSocket message error:", error);
    }
  });

  ws.on("close", () => {
    // Remove client from all user sets
    for (const [userId, userClients] of clients.entries()) {
      userClients.delete(ws);
      if (userClients.size === 0) {
        clients.delete(userId);
      }
    }
    console.log("WebSocket client disconnected");
  });
});

// Helper function to broadcast to group members
function broadcastToGroup(groupId: number, message: any) {
  // In a real implementation, you would query the database to get group members
  // and then send to their connected WebSocket clients
  const messageStr = JSON.stringify(message);
  clients.forEach((userClients) => {
    userClients.forEach((client) => {
      if (client.readyState === WebSocket.OPEN) {
        client.send(messageStr);
      }
    });
  });
}

// Serve static files in production
if (process.env.NODE_ENV === "production") {
  const publicPath = path.join(__dirname, "public");
  app.use(express.static(publicPath));

  app.get("*", (req, res) => {
    res.sendFile(path.join(publicPath, "index.html"));
  });
} else {
  // Development: Vite handles the frontend
  const { createServer: createViteServer } = await import("vite");
  const vite = await createViteServer({
    server: { middlewareMode: true },
    appType: "custom",
  });

  app.use(vite.middlewares);
}

// Error handler (must be last)
app.use(errorHandler);

const PORT = process.env.PORT || 5000;

server.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
  console.log(`WebSocket server running on ws://localhost:${PORT}/ws`);
});

// Export for WebSocket broadcasting from routes
export { broadcastToGroup };

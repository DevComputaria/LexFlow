import express from "express";
import cors from "cors";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { SSEServerTransport } from "@modelcontextprotocol/sdk/server/sse.js";
import {
  ListToolsRequestSchema,
  CallToolRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import apiRouter from "./api/index.js";
import { getToolDefinitions, getToolHandler } from "./mcp/index.js";
import { documentoSvc } from "./services/documento-service.js";
import { regraSvc } from "./services/regra-service.js";

function createMcpServer(): Server {
  const server = new Server(
    { name: "lexflow-mcp", version: "0.1.0" },
    { capabilities: { tools: {} } }
  );

  server.setRequestHandler(ListToolsRequestSchema, async () => ({
    tools: getToolDefinitions().map((definition) => ({
      name: definition.name,
      description: definition.description,
      inputSchema: definition.inputSchema,
    })),
  }));

  server.setRequestHandler(CallToolRequestSchema, async (request) => {
    const handler = getToolHandler(request.params.name);
    if (!handler) {
      return {
        content: [{ type: "text", text: `Tool desconhecida: ${request.params.name}` }],
        isError: true,
      };
    }
    return handler(request.params.arguments ?? {});
  });
  return server;
}

interface SseSession {
  server: Server;
  transport: SSEServerTransport;
}

/** Same app for the production entry point and real HTTP integration tests. */
export function createApp() {
  const app = express();
  app.use(cors({ origin: "*" }));
  app.use(express.json());

  console.log("Carregando dados regulatórios...");
  documentoSvc.carregar();
  regraSvc.carregar();
  console.log(
    `Documentos: ${documentoSvc.listar().length}, Regras: ${regraSvc.listar().length}`
  );

  app.use("/api", apiRouter);

  // One Protocol instance per SSE connection. The session ID is routing
  // information, not authentication or authorization.
  const sessions = new Map<string, SseSession>();

  app.get("/mcp", async (_req, res) => {
    const transport = new SSEServerTransport("/mcp/message", res);
    const server = createMcpServer();
    const sessionId = transport.sessionId;
    const session = { server, transport };
    sessions.set(sessionId, session);

    const cleanup = () => {
      if (sessions.get(sessionId) === session) sessions.delete(sessionId);
    };
    // Protocol.connect chains an existing close callback. Register it before
    // connecting, so disconnects also clear the routing table.
    transport.onclose = cleanup;
    res.once("close", cleanup);

    try {
      await server.connect(transport);
    } catch (error) {
      cleanup();
      console.error("Falha ao iniciar sessão MCP SSE:", error);
      if (!res.headersSent) res.status(500).end("Falha ao iniciar sessão MCP");
      else if (!res.writableEnded) res.end();
      try {
        await server.close();
      } catch (closeError) {
        console.error("Falha ao encerrar sessão MCP SSE:", closeError);
      }
    }
  });

  app.post("/mcp/message", async (req, res) => {
    const sessionId = req.query.sessionId;
    if (typeof sessionId !== "string" || !sessionId.trim()) {
      res.status(400).json({ erro: "sessionId único é obrigatório" });
      return;
    }
    const session = sessions.get(sessionId);
    if (!session) {
      res.status(404).json({ erro: "Sessão MCP não encontrada" });
      return;
    }

    try {
      // Express has already consumed the JSON stream. The SDK's third
      // argument must receive the parsed body rather than reread the stream.
      // It remains responsible for validating the JSON-RPC message.
      await session.transport.handlePostMessage(req, res, req.body);
    } catch (error) {
      // A client can disconnect between lookup and POST. Never leave the
      // HTTP request pending or attempt a second response after the SDK sent.
      console.error("Falha no POST MCP SSE:", error);
      if (!res.headersSent) res.status(500).end("Falha na sessão MCP");
      else if (!res.writableEnded) res.end();
    }
  });

  return app;
}

import { afterAll, beforeAll, describe, expect, it } from "vitest";
import type { Server as HttpServer } from "node:http";
import type { AddressInfo } from "node:net";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { SSEClientTransport } from "@modelcontextprotocol/sdk/client/sse.js";
import { createApp } from "../../app.js";

let http: HttpServer;
let base: string;
const openClients = new Set<Client>();

beforeAll(async () => {
  const app = createApp();
  http = await new Promise<HttpServer>((resolve, reject) => {
    const server = app.listen(0, "127.0.0.1", () => resolve(server));
    server.once("error", reject);
  });
  base = `http://127.0.0.1:${(http.address() as AddressInfo).port}`;
});

afterAll(async () => {
  await Promise.allSettled([...openClients].map((client) => client.close()));
  if (http) {
    const closed = new Promise<void>((resolve, reject) => {
      http.close((err) => err ? reject(err) : resolve());
    });
    http.closeAllConnections();
    await closed;
  }
});

async function connect(name: string) {
  let endpoint: URL | undefined;
  const transport = new SSEClientTransport(new URL(base + "/mcp"), {
    fetch: async (input, init) => {
      if (init?.method === "POST") {
        endpoint = new URL(input instanceof Request ? input.url : input.toString());
      }
      return fetch(input, init);
    },
  });
  const client = new Client({ name, version: "1.0.0" });
  openClients.add(client);
  try {
    await client.connect(transport, { timeout: 2_500 });
    const sessionId = endpoint?.searchParams.get("sessionId");
    expect(sessionId).toBeTruthy();
    return { client, sessionId: sessionId! };
  } catch (error) {
    await client.close();
    openClients.delete(client);
    throw error;
  }
}

async function close(client: Client) {
  await client.close();
  openClients.delete(client);
}

async function call(client: Client, name: string, args: Record<string, unknown> = {}) {
  const response = await client.callTool({ name, arguments: args }, undefined, { timeout: 2_500 });
  expect(response.isError).not.toBe(true);
  const content = response.content as Array<{ type: string; text: string }>;
  expect(content[0]?.type).toBe("text");
  return JSON.parse(content[0].text);
}

const notification = JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" });
async function post(query = "", body = notification, contentType = "application/json") {
  return fetch(`${base}/mcp/message${query}`, {
    method: "POST",
    headers: { "content-type": contentType },
    body,
    signal: AbortSignal.timeout(2_500),
  });
}

describe("MCP SSE: real HTTP transport and official SDK", () => {
  it("initializes, lists tools and reads the two existing resolutions", async () => {
    const { client } = await connect("reg08-reader");
    try {
      expect(client.getServerVersion()).toEqual({ name: "lexflow-mcp", version: "0.1.0" });
      const tools = await client.listTools(undefined, { timeout: 2_500 });
      expect(tools.tools.map(t => t.name).sort()).toEqual([
        "buscar_regras", "detalhar_regra", "listar_documentos", "listar_regras",
      ]);
      const documents = await call(client, "listar_documentos");
      expect(documents.documentos.map((d: { id: string }) => d.id).sort()).toEqual(["bcb-rc-16", "bcb-rc-17"]);
      expect((await call(client, "listar_regras", { documento_id: "bcb-rc-16" })).total).toBe(81);
      expect((await call(client, "listar_regras", { documento_id: "bcb-rc-17" })).total).toBe(36);
      expect((await call(client, "listar_regras")).total).toBe(117);
      expect(await call(client, "detalhar_regra", { regra_id: "bcb-rc-16-r01" })).toBeTruthy();
      const notFound = await client.callTool({ name: "detalhar_regra", arguments: { regra_id: "absent" } }, undefined, { timeout: 2_500 });
      expect(notFound.isError).toBe(true);
    } finally {
      await close(client);
    }
  });

  it("routes interleaved requests to two independent sessions; closing one leaves the other working", async () => {
    const [a, b] = await Promise.all([connect("reg08-a"), connect("reg08-b")]);
    try {
      expect(a.sessionId).not.toBe(b.sessionId);
      const results = await Promise.all([
        call(a.client, "listar_regras", { documento_id: "bcb-rc-16" }),
        call(b.client, "listar_regras", { documento_id: "bcb-rc-17" }),
        call(a.client, "listar_documentos"),
        call(b.client, "listar_regras"),
      ]);
      expect(results[0].total).toBe(81);
      expect(results[1].total).toBe(36);
      expect(results[2].documentos).toHaveLength(2);
      expect(results[3].total).toBe(117);

      await close(a.client);
      // Network close is asynchronous: prove the retired session disappears,
      // not merely that another client can connect.
      await expect.poll(async () => {
        const response = await post("?sessionId=" + a.sessionId);
        await response.text();
        return response.status;
      }, { timeout: 2_500, interval: 30 }).toBe(404);
      expect((await call(b.client, "listar_regras", { documento_id: "bcb-rc-17" })).total).toBe(36);
      const c = await connect("reg08-reconnect");
      try {
        expect(c.sessionId).not.toBe(a.sessionId);
        expect((await call(c.client, "listar_documentos")).documentos).toHaveLength(2);
      } finally {
        await close(c.client);
      }
    } finally {
      await close(a.client);
      await close(b.client);
    }
  }, 10_000);

  it("rejects missing, empty, duplicate and unknown routing IDs without hanging", async () => {
    for (const [query, status] of [
      ["", 400], ["?sessionId=", 400], ["?sessionId=a&sessionId=b", 400], ["?sessionId=unknown-session", 404],
    ] as const) {
      const response = await post(query);
      expect(response.status).toBe(status);
      expect(await response.json()).toHaveProperty("erro");
    }
  });

  it("rejects invalid JSON, JSON-RPC and content type while keeping the live session usable", async () => {
    const { client, sessionId } = await connect("reg08-negative");
    try {
      const query = "?sessionId=" + sessionId;
      for (const [body, type] of [["{", "application/json"], ["{}", "application/json"], [notification, "text/plain"]]) {
        const response = await post(query, body, type);
        expect(response.status).toBe(400);
        await response.text();
      }
      expect((await call(client, "listar_documentos")).documentos).toHaveLength(2);
    } finally {
      await close(client);
    }
  });

  it("preserves real REST health, documents, rules and taxonomy", async () => {
    const get = async (path: string) => {
      const response = await fetch(base + path, { signal: AbortSignal.timeout(2_500) });
      expect(response.status).toBe(200);
      return response.json();
    };
    expect(await get("/api/health")).toEqual({ status: "ok", service: "lexflow-mcp" });
    expect((await get("/api/documentos")).map((d: { id: string }) => d.id).sort()).toEqual(["bcb-rc-16", "bcb-rc-17"]);
    expect((await get("/api/regras")).total).toBe(117);
    expect((await get("/api/regras?documento_id=bcb-rc-16")).total).toBe(81);
    expect((await get("/api/regras?documento_id=bcb-rc-17")).total).toBe(36);
    expect((await get("/api/taxonomia/normativa")).catalogos).toHaveLength(2);
    expect((await get("/api/taxonomia/sbvr")).modelos).toHaveLength(2);
  });
});

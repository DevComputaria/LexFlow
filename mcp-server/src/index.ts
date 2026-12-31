import { createApp } from "./app.js";

const PORT = parseInt(process.env.PORT ?? "3001", 10);
const app = createApp();

app.listen(PORT, () => {
  console.log(`\n  LexFlow MCP Server rodando`);
  console.log(`  REST API:  http://localhost:${PORT}/api`);
  console.log(`  MCP SSE:   http://localhost:${PORT}/mcp`);
  console.log(`  Health:    http://localhost:${PORT}/api/health\n`);
});

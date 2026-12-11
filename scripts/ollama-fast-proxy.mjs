// Мост между opencode (OpenAI-совместимый API) и Ollama (нативный API).
// Зачем: Ollama /v1 игнорирует параметр think=false, поэтому opencode получает
// "размышления" модели и теряет 10-100x скорости. Прокси переводит запросы
// в нативный /api/chat с think:false и возвращает ответы в формате OpenAI.
// Запуск: node scripts/ollama-fast-proxy.mjs  (порт 8767)
// 8766 занят старым бракованным экземпляром до перезагрузки ноутбука.

import http from "node:http";

const PORT = 8767;
const OLLAMA = "http://127.0.0.1:11434";

function toOpenaiCompletion(data, model, id) {
  const msg = data.message || {};
  const toolCalls = (msg.tool_calls || []).map((tc, i) => ({
    id: `call_${id}_${i}`,
    type: "function",
    function: {
      name: tc.function?.name || "",
      arguments: typeof tc.function?.arguments === "string"
        ? tc.function.arguments
        : JSON.stringify(tc.function?.arguments ?? {}),
    },
  }));
  return {
    id: `chatcmpl-${id}`,
    object: "chat.completion",
    created: Math.floor(Date.now() / 1000),
    model,
    choices: [{
      index: 0,
      message: {
        role: "assistant",
        content: msg.content ?? "",
        ...(toolCalls.length ? { tool_calls: toolCalls } : {}),
      },
      finish_reason: toolCalls.length ? "tool_calls" : "stop",
    }],
    usage: {
      prompt_tokens: data.prompt_eval_count ?? 0,
      completion_tokens: data.eval_count ?? 0,
      total_tokens: (data.prompt_eval_count ?? 0) + (data.eval_count ?? 0),
    },
  };
}

function chunkify(payload) {
  return `data: ${JSON.stringify(payload)}\n\n`;
}

function makeChunk(id, model, delta, finishReason = null, usage = undefined) {
  const chunk = {
    id: `chatcmpl-${id}`,
    object: "chat.completion.chunk",
    created: Math.floor(Date.now() / 1000),
    model,
    choices: [{ index: 0, delta, finish_reason: finishReason }],
  };
  if (usage) chunk.usage = usage;
  return chunk;
}

function convertBody(body) {
  const out = {
    model: body.model,
    messages: body.messages,
    stream: !!body.stream,
    think: false, // главное: без "размышлений"
    keep_alive: "10m",
  };
  if (body.tools?.length) out.tools = body.tools;
  const options = {};
  if (body.temperature != null) options.temperature = body.temperature;
  if (body.top_p != null) options.top_p = body.top_p;
  const maxTok = body.max_tokens ?? body.max_completion_tokens;
  if (maxTok) options.num_predict = maxTok;
  if (Object.keys(options).length) out.options = options;
  return out;
}

async function handleChat(req, res, body) {
  const id = Date.now().toString(36);
  const upstream = await fetch(`${OLLAMA}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(convertBody(body)),
  });

  if (!upstream.ok) {
    const text = await upstream.text();
    res.writeHead(upstream.status, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ error: { message: text } }));
    return;
  }

  if (!body.stream) {
    const data = await upstream.json();
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify(toOpenaiCompletion(data, body.model, id)));
    return;
  }

  res.writeHead(200, {
    "Content-Type": "text/event-stream",
    "Cache-Control": "no-cache",
    Connection: "keep-alive",
  });
  const decoder = new TextDecoder();
  let buffer = "";
  let sawToolCall = false;
  let logChunks = 0;
  let logWrites = 0;
  let logFirstLine = "";
  for await (const part of upstream.body) {
    logChunks++;
    buffer += decoder.decode(part, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      if (!logFirstLine) logFirstLine = trimmed.slice(0, 120);
      let data;
      try { data = JSON.parse(trimmed); } catch { continue; }
      const msg = data.message || {};
      const usage = data.done ? {
        prompt_tokens: data.prompt_eval_count ?? 0,
        completion_tokens: data.eval_count ?? 0,
        total_tokens: (data.prompt_eval_count ?? 0) + (data.eval_count ?? 0),
      } : undefined;
      if (msg.tool_calls?.length) {
        sawToolCall = true;
        const delta = {
          tool_calls: msg.tool_calls.map((tc, i) => ({
            index: i,
            type: "function",
            function: {
              name: tc.function?.name || "",
              arguments: typeof tc.function?.arguments === "string"
                ? tc.function.arguments
                : JSON.stringify(tc.function?.arguments ?? {}),
            },
          })),
        };
        res.write(chunkify(makeChunk(id, body.model, delta)));
        logWrites++;
      }
      if (msg.content) {
        res.write(chunkify(makeChunk(id, body.model, { content: msg.content })));
        logWrites++;
      }
      if (data.done) {
        res.write(chunkify(makeChunk(id, body.model, {}, sawToolCall ? "tool_calls" : "stop", usage)));
        res.write("data: [DONE]\n\n");
        logWrites += 2;
      }
    }
  }
  console.log(`[stream] model=${body.model} upstreamChunks=${logChunks} writes=${logWrites} firstLine="${logFirstLine}"`);
  res.end();
}

async function handleModels(res) {
  const upstream = await fetch(`${OLLAMA}/api/tags`);
  const data = await upstream.json();
  const models = (data.models || []).map((m) => ({ id: m.name, object: "model" }));
  res.writeHead(200, { "Content-Type": "application/json" });
  res.end(JSON.stringify({ object: "list", data: models }));
}

const server = http.createServer(async (req, res) => {
  try {
    if (req.method === "GET" && req.url.startsWith("/v1/models")) return await handleModels(res);
    if (req.method === "POST" && req.url.startsWith("/v1/chat/completions")) {
      let raw = "";
      for await (const part of req) raw += part;
      return await handleChat(req, res, JSON.parse(raw || "{}"));
    }
    res.writeHead(404, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ error: { message: "Not found" } }));
  } catch (err) {
    if (!res.headersSent) res.writeHead(500, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ error: { message: String(err) } }));
  }
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`ollama-fast-proxy listening on http://127.0.0.1:${PORT}/v1`);
});

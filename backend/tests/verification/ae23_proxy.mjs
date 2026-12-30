import { readFileSync } from "node:fs";
import { request } from "node:http";
import { createServer } from "node:https";

const directory = process.argv[2];
createServer(
  {
    key: readFileSync(`${directory}/local.key`),
    cert: readFileSync(`${directory}/local.crt`),
  },
  (incoming, outgoing) => {
    const port = incoming.url.startsWith("/api/") ? 18000 : 18100;
    const upstream = request(
      {
        hostname: "127.0.0.1",
        port,
        path: incoming.url,
        method: incoming.method,
        headers: { ...incoming.headers, "x-forwarded-proto": "https" },
      },
      (reply) => {
        outgoing.writeHead(reply.statusCode, reply.headers);
        reply.pipe(outgoing);
      },
    );
    upstream.on("error", () => {
      outgoing.writeHead(502);
      outgoing.end("Local verification service unavailable");
    });
    incoming.pipe(upstream);
  },
).listen(18443, "127.0.0.1");

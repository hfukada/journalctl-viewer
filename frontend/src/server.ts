// Bun dev server for the journalctl viewer frontend.
// Serves index.html and bundles src/main.ts on the fly. The frontend talks to
// the Python backend cross-origin (CORS enabled there).

const PORT = Number(process.env.PORT ?? 3000);
const ROOT = new URL("..", import.meta.url).pathname;

const server = Bun.serve({
  port: PORT,
  async fetch(req) {
    const url = new URL(req.url);

    if (url.pathname === "/" || url.pathname === "/index.html") {
      return new Response(Bun.file(`${ROOT}index.html`), {
        headers: { "content-type": "text/html; charset=utf-8" },
      });
    }

    // Bundle the TS entrypoint to JS on request.
    if (url.pathname === "/main.js") {
      const build = await Bun.build({
        entrypoints: [`${ROOT}src/main.ts`],
        target: "browser",
      });
      if (!build.success) {
        return new Response(`build failed:\n${build.logs.join("\n")}`, {
          status: 500,
        });
      }
      return new Response(build.outputs[0], {
        headers: { "content-type": "text/javascript; charset=utf-8" },
      });
    }

    return new Response("not found", { status: 404 });
  },
});

console.log(`frontend on http://localhost:${server.port}`);

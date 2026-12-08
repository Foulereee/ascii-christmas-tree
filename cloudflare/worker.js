import page from "../html/index.html";

const methods = "GET, HEAD";
const htmlHeaders = {
  "content-type": "text/html; charset=utf-8",
  "cache-control": "public, max-age=300",
  "x-content-type-options": "nosniff",
};

export default {
  fetch(request) {
    const { method } = request;
    if (method !== "GET" && method !== "HEAD") {
      return new Response("Method Not Allowed", { status: 405, headers: { allow: methods } });
    }

    const { pathname } = new URL(request.url);
    if (pathname === "/favicon.ico") {
      return new Response(null, { status: 204 });
    }
    if (pathname !== "/" && pathname !== "/index.html") {
      return new Response(method === "HEAD" ? null : "Not Found", { status: 404 });
    }
    return new Response(method === "HEAD" ? null : page, { headers: htmlHeaders });
  },
};

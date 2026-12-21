import { defineConfig, type Plugin } from "vite";
import fs from "node:fs";
import path from "node:path";
import { renderStatic } from "./build/static-parts";

// SITE_BASE is the path the host serves the site under; SITE_URL is the production origin used for
// og:image and canonical. Both are set at deploy time.
const SITE_URL = (process.env.SITE_URL ?? "https://harsh-telecom-answer-review.dhruv249983.chatgpt.site/").replace(/\/?$/, "/");

function staticParts(): Plugin {
  return {
    name: "static-parts",
    transformIndexHtml(html, ctx) {
      if (!ctx.filename.endsWith("index.html")) return html.replaceAll("%SITE_URL%", SITE_URL);
      const data = JSON.parse(fs.readFileSync(path.resolve(__dirname, "public/data.json"), "utf8"));
      return renderStatic(html, data).replaceAll("%SITE_URL%", SITE_URL);
    },
  };
}

// No sitemap.xml while the study is unpublished: robots.txt and the noindex meta keep it out of search.
function robots(): Plugin {
  return {
    name: "robots",
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "robots.txt", source: "User-agent: *\nDisallow: /\n" });
    },
  };
}

export default defineConfig({
  base: process.env.SITE_BASE ?? "./",
  plugins: [staticParts(), robots()],
  build: {
    outDir: "dist", emptyOutDir: true, assetsDir: "app", assetsInlineLimit: 0,
    rollupOptions: { input: { main: "index.html", notfound: "404.html" } },
  },
});

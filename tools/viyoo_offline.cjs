// Run only in a disposable browser container with ingress and egress denied.
const { chromium } = require("playwright");
const lines = require("node:readline").createInterface({ input: process.stdin })[Symbol.asyncIterator]();

async function read() {
  return JSON.parse((await lines.next()).value);
}

async function render(browser, { url, html }, origin) {
  const ctx = await browser.newContext({
    serviceWorkers: "block", permissions: [], acceptDownloads: false,
  });
  try {
    let first = true;
    let failed = false;
    let finished = false;
    let chain = Promise.resolve();
    const page = await ctx.newPage();
    await ctx.route("**/*", async route => {
      if (finished) return route.abort();
      const req = route.request();
      const u = new URL(req.url());
      const kind = req.resourceType();
      if (first && kind === "document" && u.href === url) {
        first = false;
        return route.fulfill({ contentType: "text/html", body: html });
      }
      const asset = (kind === "script" && /[.]m?js$/.test(u.pathname)) ||
                    (kind === "stylesheet" && /[.]css$/.test(u.pathname));
      if (req.method() !== "GET" || u.origin !== origin || u.search || u.hash ||
          u.username || u.password || !asset) return route.abort();

      // A single outstanding request keeps responses associated with the right asset.
      chain = chain.then(async () => {
        if (failed) return route.abort();
        process.stdout.write(JSON.stringify({ kind, url: req.url() }) + "\n");
        const response = await read();
        if (!response.body) throw Error();
        return route.fulfill({
          body: Buffer.from(response.body, "base64"), contentType: response.type,
        });
      }).catch(() => {
        failed = true;
        return route.abort().catch(() => {});
      });
      return chain;
    });
    await page.goto(url, { waitUntil: "domcontentloaded", timeout: 155000 });
    await page.waitForFunction(() => document.body?.innerText.trim().length >= 350,
                               null, { timeout: 15000 });
    await page.waitForLoadState("networkidle", { timeout: 5000 }).catch(() => {});
    finished = true;
    await chain;
    if (failed || page.url() !== url) throw Error();
    const body = await page.evaluate(() => {
      document.querySelectorAll("script,style,template,noscript,iframe,svg").forEach(n => n.remove());
      return document.documentElement.outerHTML;
    });
    return body;
  } finally {
    await ctx.close();
  }
}

async function start() {
  const count = Number(process.env.VIYOO_SHELL_COUNT ?? "1");
  if (!Number.isInteger(count) || count < 1 || count > 16) throw Error("batch size");
  let doc = await read();
  const origin = new URL(doc.url).origin;
  const browser = await chromium.launch({ args: ["--disable-dev-shm-usage"] });
  try {
    for (let i = 0; i < count; i++) {
      if (i) doc = await read();
      if (new URL(doc.url).origin !== origin) throw Error("mixed origins");
      const html = await render(browser, doc, origin);
      await new Promise(resolve => process.stdout.write(JSON.stringify({ html }) + "\n", resolve));
    }
  } finally {
    await browser.close();
  }
}
start().then(() => process.exit(0)).catch(error => {
  console.error(error.name);
  process.exit(2);
});

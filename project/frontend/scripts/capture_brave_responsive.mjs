import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { chromium } from "playwright";

const projectRoot = path.resolve(process.cwd(), "..");
const screenshotDir = path.join(projectRoot, "reports/browser_qa/screenshots");
const appUrl = process.env.SII_FRONTEND_URL ?? "http://localhost:3000";
const viewports = [
  [768, 1024, "tablet"],
  [390, 844, "mobile"],
];
const routes = [
  ["overview", "/"],
  ["countries", "/countries"],
  ["individual", "/individual"],
  ["scoring", "/scoring"],
];

await mkdir(screenshotDir, { recursive: true });
const browser = await chromium.connectOverCDP("http://127.0.0.1:9222");
const context = browser.contexts()[0];
const page =
  context.pages().find((candidate) => candidate.url().startsWith(appUrl)) ??
  context.pages()[0];
const evidence = [];
const consoleErrors = [];
page.on("console", (message) => {
  if (message.type() === "error")
    consoleErrors.push({ url: page.url(), message: message.text() });
});

for (const [width, height, size] of viewports) {
  await page.setViewportSize({ width, height });
  for (const [name, route] of routes) {
    await page.goto(new URL(route, appUrl).toString(), {
      waitUntil: "domcontentloaded",
      timeout: 15000,
    });
    await page.locator("main h1").waitFor({ timeout: 10000 });
    if (route === "/")
      await page.locator(".scatter-dot").first().waitFor({ timeout: 10000 });
    await page.waitForTimeout(350);
    const file = path.join(
      screenshotDir,
      `${name}-${size}-${width}x${height}.png`,
    );
    const session = await context.newCDPSession(page);
    try {
      const capture = await session.send("Page.captureScreenshot", {
        format: "png",
        captureBeyondViewport: false,
        fromSurface: true,
      });
      await writeFile(file, Buffer.from(capture.data, "base64"));
    } finally {
      await session.detach();
    }
    const viewport = await page.evaluate(() => ({
      width: innerWidth,
      pageWidth: document.documentElement.scrollWidth,
    }));
    evidence.push({
      route,
      viewport: `${width}x${height}`,
      screenshot: path.basename(file),
      ...viewport,
    });
    console.log(`Captured ${path.basename(file)}`);
  }
}

await page.setViewportSize({ width: 1440, height: 900 });
await page.goto(appUrl, { waitUntil: "domcontentloaded" });
const report = {
  generatedAt: new Date().toISOString(),
  browserVersion: await browser.version(),
  appUrl,
  evidence,
  consoleErrors,
};
await writeFile(
  path.join(projectRoot, "reports/browser_qa/responsive_capture_results.json"),
  JSON.stringify(report, null, 2),
);
console.log(
  JSON.stringify({
    browserVersion: report.browserVersion,
    screenshots: evidence.length,
    consoleErrors: consoleErrors.length,
  }),
);
process.exit(0);

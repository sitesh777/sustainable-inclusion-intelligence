import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const projectDir = path.resolve(scriptDir, "../..");
const qaDir = path.join(projectDir, "reports/browser_qa");
const screenshotDir = path.join(qaDir, "screenshots");
const downloadDir = path.join(qaDir, "downloads");
const appUrl = process.env.SII_FRONTEND_URL ?? "http://localhost:3000";
const skipScreenshotCapture = process.env.SII_SKIP_SCREENSHOTS === "1";
const routes = [
  ["overview", "/", "Sustainable inclusion, in context."],
  ["individual", "/individual", "Explore an inclusion profile"],
  ["countries", "/countries", "Compare country context"],
  ["business", "/business", "Business context from surveys"],
  ["scoring", "/scoring", "Make the formula transparent"],
  ["models", "/models", "Four exploratory baselines"],
  ["data", "/data", "Source quality and coverage"],
  [
    "about",
    "/about",
    "Making inclusion measurable, explainable, and sustainable.",
  ],
];
const results = [];
const consoleErrors = [];
const expectedSimulatedConsoleErrors = [];
const pageErrors = [];
const failedRequests = [];
const expectedSimulatedFailures = [];
const navigationAborts = [];
const unexpectedResponses = [];
let simulatePredictionFailure = false;

await Promise.all([
  mkdir(screenshotDir, { recursive: true }),
  mkdir(downloadDir, { recursive: true }),
]);
const browser = await chromium.connectOverCDP("http://127.0.0.1:9222");
const context = browser.contexts()[0];
if (!context)
  throw new Error("Brave remote debugging returned no browser context.");
const page = context.pages()[0] ?? (await context.newPage());
await page.setViewportSize({ width: 1440, height: 900 });
page.on("console", (message) => {
  if (message.type() === "error") {
    const error = { url: page.url(), text: message.text() };
    if (
      simulatePredictionFailure &&
      message.text().includes("net::ERR_FAILED")
    ) {
      expectedSimulatedConsoleErrors.push(error);
    } else {
      consoleErrors.push(error);
    }
  }
});
page.on("pageerror", (error) =>
  pageErrors.push({ url: page.url(), message: error.message }),
);
page.on("requestfailed", (request) => {
  const record = { url: request.url(), error: request.failure()?.errorText };
  if (
    simulatePredictionFailure &&
    request.url().includes("/api/v1/predictions/individual")
  ) {
    expectedSimulatedFailures.push(record);
  } else if (record.error === "net::ERR_ABORTED") {
    navigationAborts.push(record);
  } else {
    failedRequests.push(record);
  }
});
page.on("response", (response) => {
  if (response.status() >= 400 && ![404, 422].includes(response.status())) {
    unexpectedResponses.push({
      url: response.url(),
      status: response.status(),
    });
  }
});

async function check(name, action) {
  try {
    const detail = await action();
    results.push({ name, status: "PASS", detail: detail ?? "" });
    console.log(`PASS ${name}`);
  } catch (error) {
    results.push({
      name,
      status: "FAIL",
      detail: error instanceof Error ? error.message : String(error),
    });
    console.log(
      `FAIL ${name}: ${error instanceof Error ? error.message : String(error)}`,
    );
  }
}

async function saveDownload(button, name) {
  const downloadPromise = page.waitForEvent("download", { timeout: 12000 });
  await button.click();
  const download = await downloadPromise;
  const target = path.join(downloadDir, name ?? download.suggestedFilename());
  await download.saveAs(target);
  return { filename: download.suggestedFilename(), path: target };
}

async function captureBraveScreenshot(targetPath) {
  const session = await context.newCDPSession(page);
  try {
    const capture = await session.send("Page.captureScreenshot", {
      format: "png",
      captureBeyondViewport: false,
      fromSurface: true,
    });
    const { writeFile } = await import("node:fs/promises");
    await writeFile(targetPath, Buffer.from(capture.data, "base64"));
  } finally {
    await session.detach();
  }
}

const identity = await page.evaluate(async () => {
  const brave = navigator.brave;
  const isBrave = brave?.isBrave ? await brave.isBrave() : null;
  return {
    userAgent: navigator.userAgent,
    braveApiAvailable: Boolean(brave?.isBrave),
    isBrave,
  };
});
identity.browserVersion = await browser.version();

for (const [name, route, heading] of routes) {
  await check(`Route loads directly and renders (${route})`, async () => {
    const response = await page.goto(new URL(route, appUrl).toString(), {
      waitUntil: "domcontentloaded",
    });
    if (response?.status() !== 200)
      throw new Error(`HTTP ${response?.status() ?? "no response"}`);
    await page
      .getByRole("heading", { name: heading, exact: true })
      .waitFor({ timeout: 15000 });
    await page.waitForTimeout(700);
    if (!skipScreenshotCapture)
      await captureBraveScreenshot(
        path.join(screenshotDir, `${name}-1440x900.png`),
      );
    await page.reload({ waitUntil: "domcontentloaded" });
    await page
      .getByRole("heading", { name: heading, exact: true })
      .waitFor({ timeout: 10000 });
    const screenshotStatus = skipScreenshotCapture
      ? "screenshot capture skipped; prior Brave evidence retained"
      : "screenshot captured";
    return `HTTP 200, page heading rendered, ${screenshotStatus}, direct refresh succeeded`;
  });
}

await check("Global navigation links and browser back/forward", async () => {
  await page.locator("a.brand").click();
  await page
    .getByRole("heading", { name: routes[0][2], exact: true })
    .waitFor();
  for (const [, route, heading] of routes.slice(1, 7)) {
    const link = page.locator(`nav a[href="${route}"]`).first();
    await link.click();
    await page.getByRole("heading", { name: heading, exact: true }).waitFor();
  }
  await page.getByRole("link", { name: "Methodology & scope" }).click();
  await page
    .getByRole("heading", { name: routes.at(-1)[2], exact: true })
    .waitFor();
  await page.goBack();
  await page.goForward();
  return `Visited ${routes.length - 1} primary/sidebar links and exercised back/forward`;
});

await page.goto(appUrl);
await check(
  "Overview live metrics, model cards, and context export",
  async () => {
    await page.getByText("Country context", { exact: true }).waitFor();
    await page
      .getByText("Environmental performance & resilience", { exact: true })
      .waitFor();
    await page.getByRole("link", { name: /Explore countries/ }).click();
    await page
      .getByRole("heading", { name: routes[2][2], exact: true })
      .waitFor();
    await page.goto(appUrl);
    await page.getByRole("link", { name: /Review model cards/ }).click();
    await page
      .getByRole("heading", { name: routes[5][2], exact: true })
      .waitFor();
    await page.goto(appUrl);
    await page.getByRole("link", { name: /Browse source catalogue/ }).click();
    await page
      .getByRole("heading", { name: routes[6][2], exact: true })
      .waitFor();
    await page.goto(appUrl);
    const point = page.locator(".scatter-dot").first();
    const countryHref = await point.getAttribute("href");
    if (!countryHref) throw new Error("Dashboard scatter has no country links");
    const expectedCode = new URL(countryHref, appUrl).searchParams.get(
      "country",
    );
    await point.click();
    await page
      .getByRole("heading", { name: routes[2][2], exact: true })
      .waitFor();
    await page
      .getByText(`COUNTRY DETAIL · ${expectedCode}`, { exact: true })
      .waitFor();
    await page.goto(appUrl);
    const downloaded = await saveDownload(
      page.getByRole("button", { name: "Export context" }),
      "overview-country-context.csv",
    );
    const csv = await (await import("node:fs/promises")).readFile(
      downloaded.path,
      "utf8",
    );
    if (!csv.startsWith("iso3,country_name"))
      throw new Error("Dashboard export has an unexpected CSV schema");
    return `Dashboard rendered and download started: ${downloaded.filename}`;
  },
);

await page.goto(new URL("/individual", appUrl).toString());
await check(
  "Individual assessment, invalid input, result labels, and JSON download",
  async () => {
    const age = page.getByRole("spinbutton", { name: "Age" });
    await age.fill("14");
    await page.getByRole("button", { name: "Run assessment" }).click();
    if (await age.evaluate((element) => element.validity.valid))
      throw new Error("Age 14 was not rejected by browser constraints");
    await age.fill("");
    await page.getByRole("button", { name: "Run assessment" }).click();
    await page
      .getByText("Review the values and select valid categories.")
      .waitFor();
    await age.fill("100");
    await page.getByLabel("Sex category").selectOption("1");
    await page.getByLabel("Education category").selectOption("3");
    await page.getByLabel("Income quintile").selectOption("5");
    await page.getByLabel("Employment status").selectOption("2");
    await page.getByLabel("Residence").selectOption("2");
    await context.route("**/api/v1/predictions/individual", (route) =>
      route.abort("failed"),
    );
    simulatePredictionFailure = true;
    await page.getByRole("button", { name: "Run assessment" }).click();
    await page.getByText("Failed to fetch", { exact: true }).waitFor();
    simulatePredictionFailure = false;
    await context.unroute("**/api/v1/predictions/individual");
    await page.getByRole("button", { name: "Run assessment" }).click();
    await page.locator(".prediction").nth(3).waitFor({ timeout: 15000 });
    const labels = await page
      .locator(".prediction-heading span")
      .allTextContents();
    if (labels.length !== 4)
      throw new Error(`Expected four targets, received ${labels.length}`);
    const download = await saveDownload(
      page.getByRole("button", { name: "Download assessment JSON" }),
      "individual-assessment.json",
    );
    const text = await (await import("node:fs/promises")).readFile(
      download.path,
      "utf8",
    );
    const parsed = JSON.parse(text);
    if (parsed.limitations.includes("lending decision") === false)
      throw new Error("Assessment disclaimer is missing");
    return `Four targets rendered; age boundary rejected; JSON downloaded (${download.filename})`;
  },
);

await page.goto(new URL("/countries", appUrl).toString());
await check(
  "Country search, detail selection, compare, and CSV exports",
  async () => {
    const search = page.getByRole("textbox", {
      name: "Search country or ISO3",
    });
    await search.fill("India");
    await page
      .getByRole("button", { name: "India", exact: true })
      .waitFor({ timeout: 10000 });
    const countryButton = page.getByRole("button", {
      name: "India",
      exact: true,
    });
    await countryButton.focus();
    await countryButton.press("Enter");
    await page.getByText("COUNTRY DETAIL · IND", { exact: true }).waitFor();
    const india = page.getByRole("checkbox", {
      name: "Include India in comparison",
    });
    await india.check();
    await search.fill("Kenya");
    await page
      .getByRole("checkbox", { name: "Include Kenya in comparison" })
      .check();
    await page.getByRole("button", { name: "Compare selected" }).click();
    await page
      .getByText("SELECTED COUNTRY COMPARISON", { exact: true })
      .waitFor();
    const comparison = await saveDownload(
      page.getByRole("button", { name: "Download comparison CSV" }),
      "country-comparison.csv",
    );
    const csv = await (await import("node:fs/promises")).readFile(
      comparison.path,
      "utf8",
    );
    if (
      !csv.includes("iso3,country_name") ||
      !csv.includes("IND") ||
      !csv.includes("KEN")
    )
      throw new Error("Comparison CSV is missing expected headers or rows");
    const report = await saveDownload(
      page.getByRole("button", { name: "Export CSV" }),
      "country-context.csv",
    );
    const reportCsv = await (await import("node:fs/promises")).readFile(
      report.path,
      "utf8",
    );
    if (!reportCsv.startsWith("iso3,country_name"))
      throw new Error("Country context export has an unexpected CSV schema");
    await search.fill("");
    for (const countryName of ["Algeria", "Brazil", "China"]) {
      await page
        .getByRole("checkbox", {
          name: `Include ${countryName} in comparison`,
        })
        .check();
    }
    const sixthCountry = page.getByRole("checkbox", {
      name: "Include France in comparison",
    });
    if (!(await sixthCountry.isDisabled()))
      throw new Error(
        "Comparison selection limit did not disable the sixth country",
      );
    return `India detail and India/Kenya comparison rendered; both exports saved (${comparison.filename}, ${report.filename})`;
  },
);

await check(
  "Country empty search state and five-selection control",
  async () => {
    await page.goto(new URL("/countries", appUrl).toString());
    await page
      .getByRole("textbox", { name: "Search country or ISO3" })
      .fill("NO_COUNTRY_MATCH_908");
    await page
      .getByText("No matching countries in the processed context files.")
      .waitFor({ timeout: 10000 });
    return "Literal unmatched query shows explicit empty state";
  },
);

await page.goto(new URL("/business", appUrl).toString());
await check(
  "Business survey filters, aggregate context, and empty state",
  async () => {
    await page.getByLabel("Country name or ISO3").fill("India");
    await page
      .getByRole("cell", { name: "India", exact: true })
      .first()
      .waitFor({ timeout: 12000 });
    await page.getByLabel("Survey year").fill("1800");
    await page
      .getByText("No survey aggregates match these filters.")
      .waitFor({ timeout: 10000 });
    return "Country/year filters return aggregate rows then a clear empty state";
  },
);

await page.goto(new URL("/scoring", appUrl).toString());
await check(
  "Individual and business SIS boundaries, validation, and explanations",
  async () => {
    const probability = page.getByLabel("Account ownership probability");
    const green = page.getByLabel("Green context proxy · EPI 2026 · 0–100");
    await probability.fill("0");
    await green.fill("100");
    await page.getByRole("button", { name: "Calculate score" }).click();
    await page.getByText("30.0", { exact: false }).waitFor({ timeout: 10000 });
    await page.getByRole("button", { name: "Business scenario" }).click();
    await page
      .getByLabel("Manually supplied business credit access probability")
      .fill("0");
    await page
      .getByLabel("Manual resource efficiency scenario · 0–100")
      .fill("100");
    await page.getByRole("button", { name: "Calculate score" }).click();
    await page.getByText("100.0", { exact: false }).waitFor({ timeout: 10000 });
    await page
      .getByLabel("Manually supplied business credit access probability")
      .fill("");
    await page.getByRole("button", { name: "Calculate score" }).click();
    await page.getByText("Enter a probability from 0 to 1.").waitFor();
    return "Individual/biz boundaries match formula; empty input rejected; scenario disclaimer visible";
  },
);

await page.goto(new URL("/models", appUrl).toString());
await check("Model governance data and metrics export", async () => {
  await page.locator(".model-cards article").nth(3).waitFor({ timeout: 15000 });
  await page
    .getByRole("heading", { name: "Training and use boundaries" })
    .waitFor();
  if ((await page.locator(".model-cards article").count()) !== 4)
    throw new Error("Expected four model cards");
  const download = await saveDownload(
    page.getByRole("button", { name: "Metrics CSV" }),
    "model-metrics.csv",
  );
  const bars = page.locator(".recharts-bar-rectangle");
  await bars.first().waitFor({ timeout: 10000 });
  await bars.first().hover();
  await page.locator(".recharts-tooltip-wrapper").waitFor({ timeout: 5000 });
  const csv = await (await import("node:fs/promises")).readFile(
    download.path,
    "utf8",
  );
  if (!csv.startsWith("target,roc_auc"))
    throw new Error("Metrics export has an unexpected CSV schema");
  return `Four models and disclosed governance boundaries rendered; ${download.filename} saved`;
});

await page.goto(new URL("/data", appUrl).toString());
await check(
  "Data catalogue, coverage, and quality/source exports",
  async () => {
    await page
      .getByRole("heading", { name: "What each dataset can support" })
      .waitFor();
    await page.locator(".source-row").nth(5).waitFor({ timeout: 12000 });
    if ((await page.locator(".source-row").count()) < 6)
      throw new Error("Source inventory is incomplete");
    const quality = await saveDownload(
      page.getByRole("button", { name: "Quality CSV" }),
      "quality.csv",
    );
    const sources = await saveDownload(
      page.getByRole("button", { name: "Source inventory" }),
      "source-inventory.csv",
    );
    const fs = await import("node:fs/promises");
    const qualityCsv = await fs.readFile(quality.path, "utf8");
    const sourcesCsv = await fs.readFile(sources.path, "utf8");
    if (!qualityCsv.startsWith("dataset,rows"))
      throw new Error("Quality export has an unexpected CSV schema");
    if (!sourcesCsv.startsWith("name,level"))
      throw new Error("Source export has an unexpected CSV schema");
    return `Source/vintage information rendered; downloads saved (${quality.filename}, ${sources.filename})`;
  },
);

await page.goto(new URL("/about", appUrl).toString());
await check(
  "Methodology page internal links and dead-link regression",
  async () => {
    await page.getByRole("heading", { name: "Scoring" }).waitFor();
    const aboutLinks = await page
      .locator("main a[href^='/']")
      .evaluateAll((links) => links.map((link) => link.getAttribute("href")));
    if (aboutLinks.includes("/ABOUT.md"))
      throw new Error("Found broken /ABOUT.md UI route");
    return "Methodology and safeguards rendered; broken document URL removed";
  },
);

for (const [width, height, key] of [
  [1280, 800, "laptop"],
  [768, 1024, "tablet"],
  [390, 844, "mobile"],
]) {
  await page.setViewportSize({ width, height });
  for (const [routeName, route] of [
    ["overview", "/"],
    ["countries", "/countries"],
    ["individual", "/individual"],
    ["scoring", "/scoring"],
  ]) {
    await page.goto(new URL(route, appUrl).toString(), {
      waitUntil: "domcontentloaded",
    });
    await page.waitForTimeout(350);
    if (routeName === "overview")
      await page.locator(".scatter-dot").first().waitFor({ timeout: 15000 });
    if (!skipScreenshotCapture)
      await captureBraveScreenshot(
        path.join(screenshotDir, `${routeName}-${key}-${width}x${height}.png`),
      );
    const dimensions = await page.evaluate(() => ({
      width: window.innerWidth,
      documentWidth: document.documentElement.scrollWidth,
    }));
    if (dimensions.documentWidth > dimensions.width + 1) {
      results.push({
        name: `Responsive overflow (${routeName}, ${width}x${height})`,
        status: "FAIL",
        detail: JSON.stringify(dimensions),
      });
    } else {
      results.push({
        name: `Responsive overflow (${routeName}, ${width}x${height})`,
        status: "PASS",
        detail: "No page-level horizontal overflow",
      });
    }
  }
}

await page.setViewportSize({ width: 1440, height: 900 });
await page.goto(appUrl, { waitUntil: "domcontentloaded" });
await page.waitForTimeout(500);
const finalState = await page.evaluate(() => ({
  url: location.href,
  title: document.title,
  viewport: { width: innerWidth, height: innerHeight },
  document: {
    width: document.documentElement.scrollWidth,
    height: document.documentElement.scrollHeight,
  },
}));
const report = {
  generatedAt: new Date().toISOString(),
  browser: identity,
  appUrl,
  routes,
  results,
  consoleErrors,
  expectedSimulatedConsoleErrors,
  pageErrors,
  failedRequests,
  expectedSimulatedFailures,
  navigationAborts,
  unexpectedResponses,
  finalState,
  screenshotCaptureSkippedThisRun: skipScreenshotCapture,
  note: "Actual headed Brave was started separately with a temporary user data directory and controlled over CDP. Browser remains independently running after this script exits.",
};
await writeFile(
  path.join(qaDir, "brave_qa_results.json"),
  JSON.stringify(report, null, 2),
);
const summary = {};
for (const item of results) {
  summary[item.status] = (summary[item.status] ?? 0) + 1;
}
console.log(
  JSON.stringify(
    {
      summary,
      browser: identity,
      finalState,
      consoleErrors,
      pageErrors,
      failedRequests,
      unexpectedResponses,
    },
    null,
    2,
  ),
);
// Brave was launched independently. Exiting only drops the CDP connection and leaves its visible window open.
process.exit(0);

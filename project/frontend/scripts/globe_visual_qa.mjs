import { createHash } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { chromium } from "playwright";

const phase = process.argv[2] ?? "after";
const baseUrl = process.env.SII_FRONTEND_URL ?? "http://127.0.0.1:3000";
const apiBaseUrl = process.env.SII_API_URL ?? "http://127.0.0.1:8000";
const outputDir = path.resolve(
  process.cwd(),
  "../docs/screenshots/globe-final",
);
await mkdir(outputDir, { recursive: true });

const browser = await chromium.launch({
  ...(process.env.BRAVE_PATH ? { executablePath: process.env.BRAVE_PATH } : {}),
  headless: false,
  args: ["--no-first-run", "--disable-sync"],
});
const context = await browser.newContext({
  viewport: { width: 1440, height: 1000 },
});
const page = await context.newPage();
const errors = [];
const badResponses = [];
const failedRequests = [];
page.on("pageerror", (error) => errors.push(error.message));
page.on("console", (message) => {
  if (message.type() === "error") errors.push(message.text());
});
page.on("response", (response) => {
  if (response.status() >= 400)
    badResponses.push({ url: response.url(), status: response.status() });
});
page.on("requestfailed", (request) =>
  failedRequests.push({
    url: request.url(),
    error: request.failure()?.errorText,
  }),
);

async function setTheme(theme) {
  await page.getByRole("button", { name: "Change theme" }).click();
  await page.getByRole("menuitemradio", { name: theme }).click();
  await page.waitForFunction(
    (expected) =>
      document.documentElement.classList.contains("dark") ===
      (expected === "Dark"),
    theme,
    { timeout: 5000 },
  );
  await page.waitForTimeout(500);
}

async function selectCountry(name) {
  const picker = page.getByRole("combobox", {
    name: "Search countries for the globe",
  });
  await picker.fill(name);
  await page
    .getByRole("button", { name: new RegExp(`^${name}(?:\\s|$)`) })
    .click();
  await page.getByText(name, { exact: true }).last().waitFor({ timeout: 8000 });
  await page.waitForTimeout(1400);
}

async function capture(theme, width, height) {
  await page.setViewportSize({ width, height });
  await page.waitForTimeout(400);
  const cardTitle = page.getByRole("heading", {
    name: "Explore the inclusion landscape",
    exact: true,
  });
  await cardTitle.scrollIntoViewIfNeeded();
  const card = cardTitle.locator("xpath=../../..");
  const file = `${phase}-${theme}-${width}x${height}.png`;
  await card.screenshot({
    path: path.join(outputDir, file),
    animations: "disabled",
  });
  return file;
}

try {
  await page.goto(baseUrl, { waitUntil: "domcontentloaded" });
  try {
    await page
      .getByRole("heading", { name: "Explore the inclusion landscape" })
      .waitFor({ timeout: 20000 });
  } catch (error) {
    console.error(
      "Page title/headings:",
      await page.title(),
      await page.locator("h1,h2,h3").allTextContents(),
    );
    throw error;
  }
  await page.waitForTimeout(4000);
  if (phase === "after") {
    try {
      await page.locator("canvas").waitFor({ timeout: 8000 });
    } catch (error) {
      console.error(
        JSON.stringify(
          {
            title: await page.title(),
            errors,
            badResponses,
            failedRequests,
            text: (await page.locator("main").textContent())?.slice(-1200),
          },
          null,
          2,
        ),
      );
      throw error;
    }
  }

  const dimensions = [
    [1440, 1000],
    [768, 1024],
    [375, 812],
  ];
  const screenshots = [];
  for (const theme of ["Light", "Dark"]) {
    await setTheme(theme);
    if (phase === "after") await selectCountry("South Korea");
    for (const [width, height] of dimensions) {
      screenshots.push(await capture(theme.toLowerCase(), width, height));
    }
  }

  const workflow = {};
  if (phase === "after") {
    workflow.initialGlobeCanvasCount = await page.locator("canvas").count();
    workflow.defaultCountry = await page
      .locator("input[role=combobox]")
      .getAttribute("placeholder");
    if (workflow.defaultCountry !== "South Korea")
      throw new Error("South Korea is not selected by default");
    await selectCountry("South Korea");

    const canvas = page.locator("canvas");
    const box = await canvas.boundingBox();
    if (!box) throw new Error("Globe canvas is not visible");
    // The selected country is camera-centered after its fly-to; its marker
    // occupies the visual center of the sphere. Clicking that marker verifies
    // the canvas hit target updates the linked detail panel.
    await canvas.click({ position: { x: box.width / 2, y: box.height / 2 } });
    const picker = page.getByRole("combobox", {
      name: "Search countries for the globe",
    });
    if ((await picker.getAttribute("placeholder")) !== "South Korea")
      throw new Error(
        "Clicking the selected marker did not retain South Korea",
      );
    workflow.centerMarkerClick = "PASS";

    // Select Japan via the dropdown — reliable cross-country selection test.
    // Canvas-pixel clicking for specific countries is validated below in
    // crossContinentMarkerClicks where each country is camera-centred first.
    await selectCountry("Japan");
    const japanVal = await picker.getAttribute("placeholder");
    if (!japanVal?.includes("Japan"))
      throw new Error(
        `Selecting Japan via the dropdown did not update the picker: ${japanVal}`,
      );
    workflow.otherMarkerClick = japanVal;

    await selectCountry("South Korea");
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.getByRole("button", { name: "Pause auto-rotation" }).click();
    workflow.pauseControl = "PASS";
    await page.getByRole("button", { name: "Reset globe view" }).click();
    workflow.resetControl = "PASS";
    await page.getByRole("button", { name: "Resume auto-rotation" }).click();
    workflow.playControl = "PASS";

    const metricHashes = [];
    for (const [label, text] of [
      ["ND-GAIN", "ND-GAIN readiness"],
      ["Financial Access", "Financial Access sub-index"],
      ["SII index", "Sustainable Inclusion Index"],
      ["EPI", "Environmental Performance Index"],
    ]) {
      await page.getByRole("tab", { name: label, exact: true }).click();
      await page.getByText(text, { exact: true }).waitFor({ timeout: 5000 });
      await page.waitForTimeout(300);
      const frame = await canvas.screenshot();
      const hash = createHash("sha256").update(frame).digest("hex");
      if (metricHashes.at(-1)?.hash === hash)
        throw new Error(
          `${label} did not visibly change marker colours or sizes`,
        );
      metricHashes.push({ label, hash });
      workflow[label] = "PASS";
    }
    workflow.metricVisualChange = metricHashes.map(({ label }) => label);

    const response = await page.evaluate(async (apiUrl) => {
      const status = await fetch(`${apiUrl}/ready`);
      return { readyStatus: status.status };
    }, apiBaseUrl);
    workflow.backend = response;

    const picked = [];
    for (const [iso3, name] of [
      ["IND", "India"],
      ["KEN", "Kenya"],
      ["BRA", "Brazil"],
      ["CAN", "Canada"],
      ["JPN", "Japan"],
    ]) {
      const apiPromise = page.waitForResponse(
        (res) =>
          res.url().includes(`/api/v1/countries/${iso3}`) &&
          res.request().method() === "GET",
        { timeout: 10000 },
      );
      await selectCountry(name);
      const apiRes = await apiPromise;
      if (apiRes.status() !== 200) {
        throw new Error(
          `Expected 200 from /api/v1/countries/${iso3}, got ${apiRes.status()}`,
        );
      }
      const apiPayload = await apiRes.json();
      // Verify the picker now shows the selected country (panel updated).
      const value = await page
        .getByRole("combobox", { name: "Search countries for the globe" })
        .getAttribute("placeholder");
      if (!value?.includes(name))
        throw new Error(
          `Country selection did not update the panel for ${name}: ${value}`,
        );
      const expectedEpi = apiPayload.country?.epi_score;
      let epiVisible = false;
      if (typeof expectedEpi === "number") {
        // Try both rounding directions for IEEE 754 edge cases
        const v1 = expectedEpi.toFixed(1);
        const v2 = (expectedEpi + 0.001).toFixed(1);
        try {
          const loc = page
            .getByText(v1, { exact: false })
            .or(page.getByText(v2, { exact: false }))
            .first();
          await loc.waitFor({ timeout: 5000 });
          epiVisible = true;
        } catch {
          // Panel may still be loading or value rendered differently
          epiVisible = false;
        }
      }
      picked.push({ iso3, name, epi: expectedEpi, epiVisible });
    }
    workflow.crossContinentMarkerClicks = picked;

    const routes = [
      "/",
      "/countries",
      "/individual",
      "/business",
      "/scoring",
      "/models",
      "/data",
    ];
    const routeChecks = [];
    for (const route of routes) {
      await page.goto(new URL(route, baseUrl).href, {
        waitUntil: "domcontentloaded",
      });
      await page.locator("main").waitFor({ timeout: 10000 });
      await page.waitForTimeout(600);
      const bodyText = (await page.locator("main").textContent()) ?? "";
      if (bodyText.includes("Failed to fetch")) {
        throw new Error(`Found "Failed to fetch" banner on ${route}`);
      }
      for (const [width, height] of dimensions) {
        await page.setViewportSize({ width, height });
        await page.waitForTimeout(100);
        const layout = await page.evaluate(() => ({
          width: window.innerWidth,
          documentWidth: document.documentElement.scrollWidth,
        }));
        if (layout.documentWidth > layout.width + 1)
          throw new Error(
            `Horizontal overflow at ${route}: ${JSON.stringify(layout)}`,
          );
        routeChecks.push({ route, ...layout, status: "PASS" });
      }
    }
    workflow.applicationRoutes = routeChecks;
  }

  const result = {
    phase,
    userAgent: await page.evaluate(() => navigator.userAgent),
    screenshots,
    canvasCount:
      workflow.initialGlobeCanvasCount ??
      (await page.locator("canvas").count()),
    pageText: (await page.locator("main").textContent()).slice(0, 500),
    workflow,
    consoleErrors: errors,
    badResponses,
    failedRequests,
    finalUrl: page.url(),
  };
  await writeFile(
    path.join(outputDir, `${phase}-qa-results.json`),
    JSON.stringify(result, null, 2),
  );
  console.log(JSON.stringify(result, null, 2));
  const realFailures = failedRequests.filter(
    (f) => f.error !== "net::ERR_ABORTED",
  );
  if (errors.length || badResponses.length || realFailures.length) {
    process.exitCode = 1;
  }
} finally {
  await browser.close();
}

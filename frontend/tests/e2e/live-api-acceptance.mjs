import assert from "node:assert/strict";
import { chromium } from "playwright";

const base = process.env.P0_11_LIVE_FRONTEND_URL || "http://127.0.0.1:5173";
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ acceptDownloads: true });
const page = await context.newPage();
const failedApiResponses = [];
page.on("response", async (response) => {
  if (!response.ok() && response.url().includes("/api/v1/")) {
    failedApiResponses.push({
      status: response.status(),
      url: response.url(),
      body: (await response.text().catch(() => "")).slice(0, 2000),
    });
  }
});

try {
  // No API interception is installed in this test: all login and HR requests hit
  // the ephemeral FastAPI + SQLite backend started by CI.
  await page.goto(base + "/login");
  await page.getByLabel("Company code", { exact: true }).fill("P011");
  await page.getByLabel("Username", { exact: true }).fill("admin");
  await page.getByLabel("Password", { exact: true }).fill("P0.1-11-E2E!");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.waitForURL(url => !url.pathname.startsWith("/login"), { timeout: 15000 });

  await page.goto(base + "/hr");
  await page.getByRole("tab", { name: "Attendance & Shifts", exact: true }).click();
  await page.getByRole("tab", { name: "Roster", exact: true }).click();
  await page.getByRole("cell", { name: "P011-001", exact: false }).waitFor({ timeout: 15000 });

  await page.getByRole("tab", { name: "Attendance", exact: true }).click();
  await page.getByRole("cell", { name: "complete", exact: true }).waitFor();
  await page.getByRole("heading", { name: "Raw attendance events", exact: true }).waitFor();

  await page.getByRole("tab", { name: "Corrections", exact: true }).click();
  await page.getByText("p0-11-live-employee", { exact: false }).waitFor();

  await page.getByRole("tab", { name: "Reports", exact: true }).click();
  await page.getByRole("heading", { name: "Daily attendance report", exact: true }).waitFor();
  assert.match(await page.locator("body").innerText(), /Scheduled roster days\s*1/);
  assert.match(await page.locator("body").innerText(), /Complete days\s*1/);
  await page.getByRole("button", { name: "Monthly report", exact: true }).click();
  const monthlyExport = page.getByRole("button", { name: "Export monthly CSV", exact: true });
  await monthlyExport.waitFor({ state: "visible", timeout: 15000 });
  const enableDeadline = Date.now() + 15000;
  while (!(await monthlyExport.isEnabled()) && Date.now() < enableDeadline) {
    await page.waitForTimeout(250);
  }
  if (!(await monthlyExport.isEnabled())) {
    process.stderr.write("Monthly attendance export remained disabled. API errors: " + JSON.stringify(failedApiResponses) + "\\n");
    process.stderr.write("Reports workspace text: " + (await page.locator("body").innerText()).slice(-5000) + "\\n");
  }
  assert.equal(await monthlyExport.isEnabled(), true, "Monthly CSV export should become enabled");
  const monthlyDownload = page.waitForEvent("download");
  await monthlyExport.click();
  assert.match((await monthlyDownload).suggestedFilename(), /attendance-monthly/);

  await page.getByRole("tab", { name: "Team Overview", exact: true }).click();
  await page.getByRole("heading", { name: "Supervisor / team attendance overview", exact: true }).waitFor();
  assert.match(await page.locator("body").innerText(), /Pending corrections\s*1/);
  assert.match(await page.locator("body").innerText(), /Open anomalies\s*0/);

  await page.getByRole("tab", { name: "Shifts & Assignments", exact: true }).click();
  const shiftFormSection = page.getByRole("heading", { name: "Create shift", exact: true }).locator("xpath=ancestor::section[1]");
  const shiftCatalogSection = page.locator("section").filter({ has: page.getByRole("heading", { name: "Shift catalog", exact: true }) });
  await shiftCatalogSection.getByRole("button", { name: "Edit", exact: true }).first().click();
  await shiftFormSection.getByLabel("name", { exact: true }).fill("Day Shift Live Updated");
  const shiftUpdateResponsePromise = page.waitForResponse(response =>
    response.url().includes("/api/v1/hr/shifts/p0-11-live-shift") && response.request().method() === "PUT",
  { timeout: 15000 });
  await shiftFormSection.getByRole("button", { name: "Update shift", exact: true }).click();
  const shiftUpdateResponse = await shiftUpdateResponsePromise;
  const shiftUpdateBody = await shiftUpdateResponse.text();
  assert.equal(shiftUpdateResponse.status(), 200, "Shift update failed: " + shiftUpdateBody);
  await page.getByText("DAY · Day Shift Live Updated · 09:00:00–17:00:00 · Active", { exact: false }).waitFor({ state: "visible", timeout: 15000 });
  assert.match(await page.locator("body").innerText(), /DAY · Day Shift Live Updated/);

  await shiftCatalogSection.locator("select").first().selectOption("p0-11-live-shift");
  await shiftCatalogSection.getByRole("button", { name: "Edit", exact: true }).nth(1).click();
  await shiftCatalogSection.getByLabel("name", { exact: true }).fill("Lunch break Live Updated");
  const breakUpdateResponsePromise = page.waitForResponse(response =>
    response.url().includes("/api/v1/hr/shifts/p0-11-live-shift/break-rules/p0-11-live-break") && response.request().method() === "PUT",
  { timeout: 15000 });
  await shiftCatalogSection.getByRole("button", { name: "Update break rule", exact: true }).click();
  const breakUpdateResponse = await breakUpdateResponsePromise;
  const breakUpdateBody = await breakUpdateResponse.text();
  assert.equal(breakUpdateResponse.status(), 200, "Break rule update failed: " + breakUpdateBody);
  await page.getByText("Lunch break Live Updated", { exact: false }).waitFor();

  const assignmentSection = page.getByRole("heading", { name: "Create shift assignment", exact: true }).locator("xpath=ancestor::section[1]");
  await assignmentSection.locator("select").first().selectOption("department");
  await assignmentSection.getByLabel("Department", { exact: true }).fill("Production");
  await assignmentSection.locator("select").nth(1).selectOption("p0-11-live-shift");
  const assignmentResponsePromise = page.waitForResponse(response =>
    response.url().includes("/api/v1/hr/shift-assignments") && response.request().method() === "POST",
  { timeout: 15000 });
  await assignmentSection.getByRole("button", { name: "Assign shift", exact: true }).click();
  const assignmentResponse = await assignmentResponsePromise;
  const assignmentResponseBody = await assignmentResponse.text();
  assert.equal(assignmentResponse.status(), 201, "Shift assignment POST failed: " + assignmentResponseBody);
  await page.getByText("department · Production", { exact: false }).waitFor({ state: "visible", timeout: 15000 });

  process.stdout.write("P0.1-11 LIVE API acceptance passed: login, roster, summary/events, corrections, daily/monthly reports, supervisor view, shift/break edits, and department assignment.\n");
} catch (error) {
  process.stderr.write("P0.1-11 LIVE API acceptance failed: " + (error instanceof Error ? error.stack : String(error)) + "\n");
  await page.screenshot({ path: "/tmp/p0-11-live-api-failure.png", fullPage: true }).catch(() => {});
  throw error;
} finally {
  await context.close();
  await browser.close();
}

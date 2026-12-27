import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import AxeBuilder from "@axe-core/playwright";
import { chromium } from "playwright";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendDir = path.resolve(__dirname, "..");
const repoRoot = path.resolve(frontendDir, "..");
const screenshotDir =
  process.env.SCREENSHOT_DIR ||
  path.join(frontendDir, ".playwright-screenshots");

fs.mkdirSync(screenshotDir, { recursive: true });

function assert(cond, message) {
  if (!cond) {
    throw new Error(`ASSERTION FAILED: ${message}`);
  }
}

async function waitForUrl(url, timeoutMs = 45000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const resp = await fetch(url);
      if (resp.ok) return;
    } catch {
      // keep polling
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

async function checkAxeAndOverflow(page, routeName) {
  const overflow = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
  }));
  assert(
    overflow.scrollWidth <= overflow.innerWidth + 1,
    `Horizontal overflow on ${routeName}: scrollWidth=${overflow.scrollWidth} > innerWidth=${overflow.innerWidth}`
  );

  const axe = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  const severe = axe.violations.filter(
    (v) => v.impact === "critical" || v.impact === "serious"
  );
  if (severe.length > 0) {
    console.error(`Axe violations on ${routeName}:`, JSON.stringify(severe, null, 2));
  }
  assert(
    severe.length === 0,
    `Expected 0 critical/serious axe violations on ${routeName}, got ${severe.length}`
  );
}

async function main() {
  const apiPort = 8018;
  const baseUrl = `http://127.0.0.1:${apiPort}`;

  const backendProc = spawn(
    "python",
    [
      "-m",
      "uvicorn",
      "app.main:app",
      "--app-dir",
      "backend",
      "--host",
      "127.0.0.1",
      "--port",
      String(apiPort),
      "--loop",
      "app.main:selector_loop_factory",
    ],
    {
      cwd: repoRoot,
      stdio: ["ignore", "pipe", "pipe"],
      env: { ...process.env },
    }
  );

  let backendLogs = "";
  backendProc.stdout.on("data", (d) => {
    backendLogs += d.toString();
  });
  backendProc.stderr.on("data", (d) => {
    backendLogs += d.toString();
  });

  const browser = await chromium.launch({ headless: true });

  try {
    await waitForUrl(`${baseUrl}/health/ready`, 45000);
    console.log("Backend ready at", baseUrl);

    const context = await browser.newContext({
      viewport: { width: 1280, height: 800 },
    });
    const page = await context.newPage();

    const pageErrors = [];
    page.on("pageerror", (err) => pageErrors.push(err.message));

    const uniqueEmail = `e2e-${Date.now()}@twiggy.test`;
    const password = "TwiggyStrongPass!2026";

    // 1. Signup (S01) -> Setup (S02) -> Home (S03)
    await page.goto(`${baseUrl}/signup`, { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(screenshotDir, "01-signup-desktop.png") });
    await checkAxeAndOverflow(page, "S01 /signup");

    await page.fill("#su-email", uniqueEmail);
    await page.fill("#su-password", password);
    await page.click('button[type="submit"]:has-text("Create Account")');
    await page.waitForURL("**/setup", { timeout: 15000 });
    await page.waitForSelector('h1:has-text("Confirm Your Food Safety Profile")');
    await checkAxeAndOverflow(page, "S02 /setup");

    await page.click('button:has-text("Vegetarian")');
    await page.click('button:has-text("Peanut")');
    await page.click('button:has-text("Save & Start Exploring")');
    await page.waitForURL(`${baseUrl}/`, { timeout: 15000 });
    await page.waitForSelector('h1:has-text("Restaurants in Bengaluru")');
    await page.waitForSelector('a:has-text("View Menu")');
    await page.screenshot({ path: path.join(screenshotDir, "02-home-desktop.png") });
    await checkAxeAndOverflow(page, "S03 /");

    // 2. Compare two restaurants (S16)
    const compareButtons = page.locator('button:has-text("Compare")');
    assert((await compareButtons.count()) >= 2, "Expected >= 2 Compare buttons on Home");
    await compareButtons.nth(0).click();
    await compareButtons.nth(1).click();
    await page.click('a:has-text("Compare (2)")');
    await page.waitForURL("**/compare**");
    await page.waitForSelector('h1:has-text("Restaurant Comparison")');
    await checkAxeAndOverflow(page, "S16 /compare");

    // 3. Search (S04), Favourites (EX1), Dish Detail Modal (S06), Cart Conflict Modal
    await page.goto(`${baseUrl}/search`, { waitUntil: "networkidle" });
    await page.fill('input[aria-label="Search query"]', "Masala Dosa");
    await page.waitForSelector("article h3", { timeout: 15000 });
    await page.locator('button[aria-label*="to favourites"]').first().click();
    await page.waitForSelector('button[aria-label*="from favourites"]', { timeout: 10000 });
    await page.waitForSelector('button:has-text("Masala Dosa")', { timeout: 10000 });
    await page.screenshot({ path: path.join(screenshotDir, "03-search-desktop.png") });
    await checkAxeAndOverflow(page, "S04 /search");

    // Inspect first dish modal (S06)
    await page.locator('button:has-text("Details & variants")').first().click();
    await page.waitForSelector('[role="dialog"]');
    await page.locator('[role="dialog"] button:has-text("Add")').first().click();
    await page.waitForTimeout(1000);

    // Visit a second restaurant via Home and try adding -> verify ReplaceCartModal
    await page.goto(`${baseUrl}/`, { waitUntil: "networkidle" });
    await page.waitForSelector('a:has-text("View Menu")');
    await page.locator('a:has-text("View Menu")').nth(1).click();
    await page.waitForURL("**/r/**");
    await page.waitForSelector("article h3");
    await checkAxeAndOverflow(page, "S05 /r/:id");

    const addBtns = page.locator('button:has-text("Add")');
    if ((await addBtns.count()) > 0) {
      await addBtns.first().click();
      // ReplaceCartModal triggers if restaurant differs (best-effort)
      const replaceModalVisible = await page
        .locator('text="Replace current cart?"')
        .isVisible()
        .catch(() => false);
      if (replaceModalVisible) {
        await page.click('button:has-text("Replace Cart")');
        await page.waitForSelector('text="Cart replaced"');
      }
    }

    // 4. Cart (S08) + Save Meal Combo (EX2) + Saved Page (S17) -> Checkout Preview (S09)
    await page.goto(`${baseUrl}/cart`, { waitUntil: "networkidle" });
    await page.waitForSelector('h1:has-text("Your Cart")');
    await page.fill('input[aria-label="Saved meal combination name"]', "Playwright Lunch Combo");
    await page.click('button:has-text("Save Meal Combo")');
    await page.waitForSelector("text=Meal combination saved", { timeout: 10000 });
    await checkAxeAndOverflow(page, "S08 /cart");

    await page.goto(`${baseUrl}/saved`, { waitUntil: "networkidle" });
    await page.waitForSelector("text=Playwright Lunch Combo", { timeout: 10000 });
    await page.waitForSelector("text=Favourite Dishes (1)", { timeout: 10000 });
    await checkAxeAndOverflow(page, "S17 /saved");

    await page.goto(`${baseUrl}/cart`, { waitUntil: "networkidle" });
    await page.waitForSelector('a:has-text("Review Order")');
    await page.click('a:has-text("Review Order")');
    await page.waitForURL("**/checkout");
    await page.waitForSelector('h1:has-text("Order Preview & Confirmation")');
    await page.waitForSelector('button:has-text("Confirm & Place Order")');
    await page.screenshot({ path: path.join(screenshotDir, "04-checkout-desktop.png") });
    await checkAxeAndOverflow(page, "S09 /checkout");

    await page.click('button:has-text("Confirm & Place Order")');
    await page.waitForURL("**/orders/**", { timeout: 15000 });
    await page.waitForSelector("text=Simulated order progression");
    await page.waitForSelector("text=Live SSE order updates active");
    await page.reload({ waitUntil: "networkidle" });
    await page.waitForSelector("text=Live SSE order updates active");
    await page.screenshot({ path: path.join(screenshotDir, "05-order-track-desktop.png") });
    await checkAxeAndOverflow(page, "S10 /orders/:id");

    // Cancel order
    await page.click('button:has-text("Cancel Order")');
    await page.waitForSelector("text=Cancel this order?");
    await page.click('button:has-text("Confirm Cancel")');
    await page.waitForSelector("text=CANCELLED", { timeout: 10000 });

    // Orders History (S11) + Reorder
    await page.goto(`${baseUrl}/orders`, { waitUntil: "networkidle" });
    await page.waitForSelector('h1:has-text("Order History")');
    await checkAxeAndOverflow(page, "S11 /orders");
    await page.locator('button:has-text("Reorder")').first().click();

    // 5. Genie Chat (S07) - Hinglish + Correlated Tool Trace + Voice Unavailable Fallback (V4)
    await page.goto(`${baseUrl}/genie`, { waitUntil: "networkidle" });
    await page.waitForSelector('h1:has-text("Twiggy Genie")');
    await page.waitForSelector("text=No: Peanut");
    await page.screenshot({ path: path.join(screenshotDir, "06-genie-desktop.png") });
    await checkAxeAndOverflow(page, "S07 /genie");

    // Verify Voice fallback notice when browser lacks microphone/SpeechRecognition
    await page.click('button[aria-label="Start voice input"]');
    await page.waitForSelector("text=Voice");

    await page.fill("#genie-composer", "Do masala dosa bina moongfali 300 ke andar dikhao");
    await page.click('button:has-text("Send")');
    await page.waitForSelector("text=Real Tool Trace", { timeout: 30000 });
    await page.click('button:has-text("Real Tool Trace")');
    await page.waitForSelector("text=tr_1");

    // 5b. Preference Memory page (S13 cold start)
    await page.goto(`${baseUrl}/memory`, { waitUntil: "networkidle" });
    await page.waitForSelector('h1:has-text("Genie Preferences & Memory")');
    await page.waitForSelector("text=Nothing learned yet");
    await checkAxeAndOverflow(page, "S13 /memory");

    // 6. Profile (S12) + Connect MCP (S14) + Suggestions (S18) + Notices (S20) + 404 (S21)
    await page.goto(`${baseUrl}/profile`, { waitUntil: "networkidle" });
    await page.waitForSelector('h1:has-text("Profile & Dietary Safety")');
    await page.fill('input[placeholder*="Label"]', "Home");
    await page.fill('input[placeholder*="Street"]', "100 Feet Road Indiranagar");
    await page.click('button:has-text("Add Address")');
    await page.waitForSelector("text=100 Feet Road Indiranagar");
    await checkAxeAndOverflow(page, "S12 /profile");

    await page.goto(`${baseUrl}/connect`, { waitUntil: "networkidle" });
    await page.waitForSelector('h1:has-text("Connect AI Assistant (MCP)")');
    await page.click('button:has-text("Test Connection")');
    await page.waitForSelector("text=Streamable HTTP MCP active");
    await page.click('button:has-text("Generate Token")');
    await page.waitForSelector("text=Copy Your Bearer Token Once");
    await page.click('[role="dialog"] button:has-text("Done")');
    await page.locator('button:has-text("Revoke")').first().click();
    await page.waitForSelector("text=Revoked / Expired");
    await page.screenshot({ path: path.join(screenshotDir, "07-connect-desktop.png") });
    await checkAxeAndOverflow(page, "S14 /connect");

    await page.goto(`${baseUrl}/suggestions`, { waitUntil: "networkidle" });
    await page.waitForSelector('h1:has-text("Meal Suggestions")');
    await page.waitForSelector("text=IST Meal Window");
    const optOutBtn = page.locator('button:has-text("Opt Out of Weather Context")');
    if (await optOutBtn.count()) {
      await optOutBtn.click();
      await page.waitForSelector("text=Time-Only Fallback Active");
      await page.click('button:has-text("Enable Weather Context")');
    }
    await page.screenshot({ path: path.join(screenshotDir, "08-suggestions-desktop.png") });
    await checkAxeAndOverflow(page, "S18 /suggestions");

    // 6b. Two-context Group Ordering E2E flow (Host desktop + Unauthenticated Guest mobile)
    await page.goto(`${baseUrl}/groups`, { waitUntil: "networkidle" });
    await page.waitForSelector('h1:has-text("Group Ordering")');
    await page.fill("#grp-title", "Playwright Team Lunch");
    await page.fill("#grp-budget", "350");
    await page.click('button:has-text("Create Group & Invite Link")');
    await page.waitForSelector("text=Shareable Invite Link", { timeout: 15000 });
    const inviteUrl = (
      await page.locator("text=Shareable Invite Link >> .. >> p.font-mono").innerText()
    ).trim();
    assert(inviteUrl.includes("/g/grp_"), `Unexpected group invite URL: ${inviteUrl}`);
    await page.screenshot({ path: path.join(screenshotDir, "09-groups-host-desktop.png") });
    await checkAxeAndOverflow(page, "S15 /groups host");

    const guestContext = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const guestPage = await guestContext.newPage();
    guestPage.on("pageerror", (err) => pageErrors.push(err.message));
    await guestPage.goto(inviteUrl, { waitUntil: "networkidle" });
    await guestPage.waitForSelector('h2:has-text("Join Group Basket")');
    await guestPage.fill("#guest-name", "Aarav");
    await guestPage.click('button:has-text("Jain")');
    await guestPage.click('button:has-text("peanut")');
    await guestPage.click('button:has-text("Join Group Basket")');
    await guestPage.waitForSelector("text=Participants (2)", { timeout: 15000 });
    await guestPage.waitForSelector("text=Informational per-person split only");
    await guestPage.locator('button:has-text("Add to Group")').first().waitFor({ timeout: 15000 });
    await guestPage.locator('button:has-text("Add to Group")').first().click();
    await guestPage.waitForSelector("text=Add More (1)", { timeout: 15000 });
    await guestPage.screenshot({ path: path.join(screenshotDir, "10-groups-guest-mobile.png") });
    await checkAxeAndOverflow(guestPage, "S15 /g/:invite guest mobile");
    await guestContext.close();

    // Host refreshes, verifies Aarav's line, previews, and places real Group Order
    await page.click('button:has-text("Refresh")');
    await page.waitForSelector("text=Aarav", { timeout: 15000 });
    await page.click('button:has-text("Preview Group Order")');
    await page.waitForSelector("text=Confirmed Group Total", { timeout: 15000 });
    const ackBoxes = page.locator('input[type="checkbox"]');
    const ackCount = await ackBoxes.count();
    for (let i = 0; i < ackCount; i++) {
      await ackBoxes.nth(i).check();
    }
    await page.click('button:has-text("Place Group Order")');
    await page.waitForURL(/\/orders\//, { timeout: 15000 });
    await page.waitForSelector("text=Back to Orders", { timeout: 15000 });
    await page.waitForSelector("text=Aarav", { timeout: 15000 });

    await page.goto(`${baseUrl}/notices`, { waitUntil: "networkidle" });
    await page.waitForSelector('h1:has-text("Data Sources, Safety & Disclaimers")');
    await page.waitForSelector("text=Live Activity & Order Notices", { timeout: 10000 });
    const dismissBtn = page.locator('button:has-text("Dismiss")').first();
    if (await dismissBtn.count()) {
      await dismissBtn.click();
      await page.waitForSelector("text=Notice dismissed", { timeout: 10000 });
    }
    await checkAxeAndOverflow(page, "S20 /notices");

    // 7. Mobile 360px + Tablet 768px visual & overflow checks
    await page.setViewportSize({ width: 360, height: 800 });
    for (const route of ["/", "/search", "/genie", "/cart", "/memory", "/profile", "/groups", "/suggestions", "/saved", "/notices"]) {
      await page.goto(`${baseUrl}${route}`, { waitUntil: "networkidle" });
      const cleanName = route === "/" ? "home" : route.slice(1);
      await page.screenshot({
        path: path.join(screenshotDir, `mobile-360-${cleanName}.png`),
      });
      await checkAxeAndOverflow(page, `MOBILE 360 ${route}`);
    }

    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto(`${baseUrl}/`, { waitUntil: "networkidle" });
    await page.screenshot({ path: path.join(screenshotDir, "tablet-768-home.png") });
    await checkAxeAndOverflow(page, "TABLET 768 /");

    // 8. Browser-level Voice V1 editable transcript + V2 TTS barge-in verification (using test-page Web Speech shim)
    const voicePage = await context.newPage();
    voicePage.on("pageerror", (err) => pageErrors.push(err.message));
    await voicePage.addInitScript(() => {
      window.__ttsCancelCalls = 0;
      window.__ttsSpeakCalls = 0;
      const fakeSynth = {
        speaking: false,
        cancel() {
          window.__ttsCancelCalls += 1;
          this.speaking = false;
        },
        speak(utter) {
          window.__ttsSpeakCalls += 1;
          this.speaking = true;
          if (utter && typeof utter.onstart === "function") utter.onstart();
        },
        getVoices() {
          return [];
        },
      };
      try {
        Object.defineProperty(window, "speechSynthesis", { value: fakeSynth, configurable: true });
      } catch {
        window.speechSynthesis.cancel = fakeSynth.cancel.bind(fakeSynth);
        window.speechSynthesis.speak = fakeSynth.speak.bind(fakeSynth);
      }
      window.SpeechSynthesisUtterance = function (txt) {
        this.text = txt;
        this.lang = "en-IN";
      };
      window.SpeechRecognition = class {
        constructor() {
          this.lang = "en-IN";
          this.interimResults = true;
          this.continuous = false;
        }
        start() {
          setTimeout(() => {
            if (typeof this.onresult === "function") {
              this.onresult({
                resultIndex: 0,
                results: {
                  length: 1,
                  0: { isFinal: true, 0: { transcript: "do masala dosa bina moongfali 300 ke andar" } },
                },
              });
            }
            if (typeof this.onend === "function") this.onend();
          }, 50);
        }
        stop() {}
      };
    });
    await voicePage.goto(`${baseUrl}/genie`, { waitUntil: "networkidle" });
    await voicePage.click('button:has-text("Voice Reply Off")');
    await voicePage.waitForSelector('button:has-text("Voice Reply On")');
    await voicePage.click('button[aria-label="Start voice input"]');
    await voicePage.waitForSelector("text=Voice transcript ready");
    const draftVal = await voicePage.inputValue("#genie-composer");
    assert(
      draftVal.includes("bina moongfali"),
      `Expected editable STT transcript in composer, got: ${draftVal}`
    );
    await voicePage.click('button:has-text("Send")');
    await voicePage.waitForSelector("text=safe options mile hain", { timeout: 25000 });
    await voicePage.locator('button:has-text("Real Tool Trace")').last().click();
    await voicePage.waitForSelector("text=tr_1", { timeout: 10000 });
    await voicePage.waitForFunction(() => window.__ttsSpeakCalls >= 1, null, { timeout: 10000 });
    // Typing while TTS is speaking immediately triggers barge-in cancel()
    await voicePage.fill("#genie-composer", "track my order");
    const cancelCount = await voicePage.evaluate(() => window.__ttsCancelCalls);
    assert(cancelCount >= 2, `Expected TTS barge-in cancel >= 2, got ${cancelCount}`);
    await voicePage.close();

    assert(pageErrors.length === 0, `Uncaught page errors: ${pageErrors.join("; ")}`);
    console.log("ALL PLAYWRIGHT E2E + AXE-CORE + RESPONSIVE CHECKS PASSED!");
  } catch (err) {
    console.error("E2E FAILURE:", err);
    console.error("Recent backend output:\n", backendLogs.slice(-3000));
    process.exitCode = 1;
  } finally {
    await browser.close();
    backendProc.kill("SIGTERM");
  }
}

main();

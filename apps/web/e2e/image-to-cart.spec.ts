import { test, expect } from "@playwright/test";
import path from "node:path";

// Required: same Clerk + stack prerequisites as daily-sync.spec.ts.
// The image-to-cart graph runs LLM image-recognition and Instamart MCP, so a
// fixture/test provider is needed for deterministic timing.

test("image-to-cart: drop photo -> review cart -> approve", async ({ page }) => {
  test.setTimeout(180_000);

  await page.goto("/sign-in");
  await page.getByLabel(/email/i).fill(process.env.E2E_TEST_EMAIL!);
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByLabel(/password/i).fill(process.env.E2E_TEST_PASSWORD!);
  await page.getByRole("button", { name: /continue/i }).click();
  await page.waitForURL(/\/dashboard|\/onboarding/);
  if (page.url().includes("onboarding")) {
    await page.getByRole("button", { name: /next/i }).click();
    await page.getByRole("button", { name: /finish/i }).click();
    await page.waitForURL(/\/dashboard/);
  }

  // Drop the image — react-dropzone exposes a hidden <input type="file">.
  const fileInput = page.locator('input[type="file"]');
  await fileInput.setInputFiles(
    path.join(__dirname, "fixtures", "test-meal.jpg"),
  );
  await page.waitForURL(/\/sync\/.+/);

  await expect(
    page.getByText(/Identifying ingredients|Awaiting approval/i),
  ).toBeVisible({ timeout: 90_000 });
  await page.getByRole("button", { name: /approve/i }).click();
  await expect(page.getByText(/order placed/i)).toBeVisible({
    timeout: 30_000,
  });
});

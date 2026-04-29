import { test, expect } from "@playwright/test";

// This test assumes a "test-mode" Clerk user is pre-seeded and
// E2E_TEST_EMAIL / E2E_TEST_PASSWORD are set. See apps/web/README.md for setup.
// Required infra: orchestrator + inventory + Mongo + Redis + nutrition_dna seed
// + a fixture/test LLM provider so the daily-sync graph runs deterministically.

test("daily sync: log intake -> get recommendation -> approve", async ({
  page,
}) => {
  test.setTimeout(120_000);

  // 1. Sign in (Clerk test mode bypass)
  await page.goto("/sign-in");
  await page.getByLabel(/email/i).fill(process.env.E2E_TEST_EMAIL!);
  await page.getByRole("button", { name: /continue/i }).click();
  await page.getByLabel(/password/i).fill(process.env.E2E_TEST_PASSWORD!);
  await page.getByRole("button", { name: /continue/i }).click();
  await page.waitForURL(/\/dashboard|\/onboarding/);

  // 2. Skip onboarding if already done
  if (page.url().includes("onboarding")) {
    await page.getByRole("button", { name: /next/i }).click();
    await page.getByRole("button", { name: /finish/i }).click();
    await page.waitForURL(/\/dashboard/);
  }

  // 3. Log intake
  await page.getByRole("button", { name: /\+ Whey Protein/i }).click();
  await expect(page.getByText(/Logged|Whey Protein/)).toBeVisible();

  // 4. Start daily sync
  await page.getByRole("button", { name: /tonight/i }).click();
  await page.waitForURL(/\/sync\/.+/);

  // 5. Wait for HITL card
  await expect(page.getByText(/Awaiting approval|tonight/i)).toBeVisible({
    timeout: 60_000,
  });
  await page.getByRole("button", { name: /approve/i }).click();

  // 6. Confirm completion
  await expect(page.getByText(/order placed/i)).toBeVisible({
    timeout: 30_000,
  });
});

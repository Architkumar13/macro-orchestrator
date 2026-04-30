import { expect, test } from "@playwright/test";
import path from "node:path";

// Same prerequisites as daily-sync.spec.ts and image-to-cart.spec.ts:
// - full stack up (`make dev`)
// - E2E_TEST_EMAIL / E2E_TEST_PASSWORD env vars wired to a Clerk test user
// - mock MCP + LLM provider for deterministic timing

async function signIn(page: import("@playwright/test").Page) {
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
}

test("cook_or_order: upload → cooking pill → choice → cook page → +/- adds to grocery cart", async ({
  page,
}) => {
  test.setTimeout(180_000);

  await signIn(page);

  await page
    .locator('input[type="file"]')
    .setInputFiles(path.join(__dirname, "fixtures", "test-meal.jpg"));
  await page.waitForURL(/\/sync\/.+/);

  // Cooking pill cycles through the three states. We don't insist on order
  // because vision/recipes/restaurants can race past in <1s with mocks; the
  // important thing is "Plating up" or the final ChoiceScreen surfaces.
  await expect(
    page.getByRole("link", { name: /Let's Cook/ }),
  ).toBeVisible({ timeout: 90_000 });

  await page.getByRole("link", { name: /Let's Cook/ }).click();
  await expect(page).toHaveURL(/\/cook$/);

  // Recipe + ingredients pair: classic ghar variation must be present.
  await expect(page.getByText(/classic ghar/i)).toBeVisible({
    timeout: 15_000,
  });

  // Click the first "Add one" button (lucide-plus icon) and verify the
  // grocery cart navbar badge becomes 1.
  await page.getByRole("button", { name: /Add one/i }).first().click();
  await expect(
    page.locator('button[aria-label="Grocery cart"]').locator(".bg-red-500"),
  ).toBeVisible({ timeout: 10_000 });
});

test("cook_or_order: upload → choice → order → add → checkout → HITL approve", async ({
  page,
}) => {
  test.setTimeout(180_000);

  await signIn(page);

  await page
    .locator('input[type="file"]')
    .setInputFiles(path.join(__dirname, "fixtures", "test-meal.jpg"));
  await page.waitForURL(/\/sync\/.+/);

  await expect(
    page.getByRole("link", { name: /Let's Order/ }),
  ).toBeVisible({ timeout: 90_000 });
  await page.getByRole("link", { name: /Let's Order/ }).click();
  await expect(page).toHaveURL(/\/order$/);

  // Pick the first restaurant.
  await page.getByRole("button", { name: /Add to cart/i }).first().click();

  // Open the food cart drawer from the navbar.
  await page.locator('button[aria-label="Food cart"]').click();
  await page.getByRole("button", { name: /Checkout/i }).click();

  // HITLToaster surfaces the approval card; approve it.
  await expect(page.getByRole("button", { name: /^Approve$/ })).toBeVisible({
    timeout: 10_000,
  });
  await page.getByRole("button", { name: /^Approve$/ }).click();

  // After order_placed the food cart badge clears.
  await expect(
    page.locator('button[aria-label="Food cart"]').locator(".bg-red-500"),
  ).not.toBeVisible({ timeout: 15_000 });
});

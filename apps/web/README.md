This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.

## Running E2E (Playwright)

The specs in `e2e/` exercise the daily-sync and image-to-cart user journeys
end-to-end against a live stack.

### Prerequisites

1. **Clerk test-mode user.** Set:
   - `E2E_TEST_EMAIL` — a Clerk test-mode email (e.g. `your+clerk_test@example.com`)
   - `E2E_TEST_PASSWORD` — its password

   See https://clerk.com/docs/testing/playwright for test-mode setup.

2. **Catch-all sign-in route.** The specs navigate to `/sign-in`, so the app
   needs `app/sign-in/[[...sign-in]]/page.tsx` mounting Clerk's `<SignIn />`
   component (and `NEXT_PUBLIC_CLERK_SIGN_IN_URL=/sign-in`). The landing page
   today only uses `<SignInButton>` modal, which redirects to Clerk-hosted
   UI — that flow isn't reachable from the spec.

3. **Stack running locally.**
   - `apps/orchestrator` on `NEXT_PUBLIC_ORCHESTRATOR_URL`
   - `apps/inventory` on `NEXT_PUBLIC_INVENTORY_URL`
   - Mongo + Redis
   - The `nutrition_dna` collection seeded (so quick-add intake parses)
   - A fixture or low-cost LLM provider (cart-builder + image-recogniser run
     real LLM calls)

4. **Install browsers** (one-time):

   ```bash
   pnpm exec playwright install --with-deps chromium
   ```

### Run

```bash
pnpm exec playwright test
```

Traces land in `test-results/` on failure.

"use client";
import { useAuth, UserButton } from "@clerk/nextjs";
import Link from "next/link";

import { HITLToaster } from "@/components/HITLToaster";
import { NavCart } from "@/components/NavCart";

/**
 * Top bar visible on authenticated pages. Houses the dual cart (food +
 * grocery), the user button, and the floating HITLToaster for cart-driven
 * approval prompts. Hidden when the session is absent so the cart icons
 * (which would 401 anyway) don't render on the landing page.
 */
export function Navbar() {
  const { isSignedIn } = useAuth();
  if (!isSignedIn) return null;

  return (
    <>
      <header className="border-b bg-white">
        <div className="container mx-auto flex h-14 items-center justify-between px-4">
          <Link href="/dashboard" className="font-semibold">
            Macro-Orchestrator
          </Link>
          <div className="flex items-center gap-2">
            <NavCart kind="food" />
            <NavCart kind="grocery" />
            <div className="ml-2">
              <UserButton />
            </div>
          </div>
        </div>
      </header>
      <HITLToaster />
    </>
  );
}

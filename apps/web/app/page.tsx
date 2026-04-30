import { SignInButton, SignUpButton } from "@clerk/nextjs";
import { auth } from "@clerk/nextjs/server";
import { redirect } from "next/navigation";
import { Button } from "@/components/ui/button";

export default async function Landing() {
  const { userId } = await auth();
  if (userId) redirect("/dashboard");

  return (
    <main className="container mx-auto py-24 max-w-2xl text-center space-y-6">
      <h1 className="text-5xl font-bold">Macro-Orchestrator</h1>
      <p className="text-lg text-muted-foreground">
        An agentic dietitian and personal shopper. Hits your protein target
        without manual calorie counting. Snap a meal photo, get a queued
        Instamart cart.
      </p>
      <div className="flex justify-center gap-3">
        <SignUpButton mode="modal">
          <Button size="lg">Sign up</Button>
        </SignUpButton>
        <SignInButton mode="modal">
          <Button size="lg" variant="outline">
            Sign in
          </Button>
        </SignInButton>
      </div>
    </main>
  );
}

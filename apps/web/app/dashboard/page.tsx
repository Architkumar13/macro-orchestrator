import { MacrosHeroCard } from "@/components/MacrosHeroCard";
import { IntakeQuickAdd } from "@/components/IntakeQuickAdd";
import { ImageDropzone } from "@/components/ImageDropzone";

export default function DashboardPage() {
  return (
    <div className="container mx-auto py-10 grid gap-6 lg:grid-cols-3">
      <div className="lg:col-span-2 space-y-6">
        <MacrosHeroCard />
        <ImageDropzone />
      </div>
      <div>
        <IntakeQuickAdd />
      </div>
    </div>
  );
}

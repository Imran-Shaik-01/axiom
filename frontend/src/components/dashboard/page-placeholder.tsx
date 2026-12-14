import type { LucideIcon } from "lucide-react";

export function PagePlaceholder({
  icon: Icon,
  title,
  description,
}: {
  icon: LucideIcon;
  title: string;
  description: string;
}) {
  return (
    <div className="grid min-h-[60vh] place-items-center rounded-2xl border border-dashed">
      <div className="max-w-sm px-6 text-center">
        <div className="bg-brand-gradient mx-auto mb-5 grid size-12 place-items-center rounded-xl text-white">
          <Icon className="size-6" />
        </div>
        <h2 className="text-xl font-semibold">{title}</h2>
        <p className="mt-2 text-sm text-muted-foreground">{description}</p>
      </div>
    </div>
  );
}

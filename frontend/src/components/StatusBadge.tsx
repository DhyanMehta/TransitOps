import { cn } from "@/lib/utils";
import { STATUS_STYLES } from "@/lib/transitops";

export function StatusBadge({ label, className }: { label: string; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold",
        STATUS_STYLES[label] ?? "bg-slate-100 text-slate-700 ring-1 ring-slate-200",
        className,
      )}
    >
      {label}
    </span>
  );
}

export function statusToneClass(label: string): string {
  return STATUS_STYLES[label] ?? "bg-slate-100 text-slate-700 ring-1 ring-slate-200";
}

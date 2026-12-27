import { ReactNode } from "react";
import { Portrait } from "./art";

export const FIELD: Record<string, string> = {
  coordinator: "bg-milk text-night", researcher: "bg-sun text-night", editor: "bg-plum text-milk", presenter: "bg-coral text-night",
};

/** A staff ID badge: slot, name, a line of text and the portrait. */
export function Badge({ who, name, children, className = "" }: { who: string; name: string; children?: ReactNode; className?: string }) {
  return (
    <div className={`@container relative flex h-full flex-col overflow-hidden ${FIELD[who]} ${className}`}>
      <span aria-hidden className="mx-auto mt-3 h-2 w-10 rounded-full bg-night/85" />
      <div className="px-[8cqw] pt-3">
        <div className="text-[clamp(11px,13.5cqw,20px)] leading-tight font-medium tracking-tight">{name}</div>
        {children && <div className="mt-0.5 text-sm">{children}</div>}
      </div>
      <Portrait who={who} className="mt-auto block w-full overflow-visible px-2 pt-3" />
    </div>
  );
}

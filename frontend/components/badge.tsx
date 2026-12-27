import { ReactNode } from "react";
import { Portrait } from "./art";

export const FIELD: Record<string, string> = {
  coordinator: "bg-milk text-night", researcher: "bg-sun text-night", editor: "bg-plum text-milk",
};

/** A staff ID badge: slot, name, a line of text and the portrait. */
export function Badge({ who, name, children, className = "" }: { who: string; name: string; children?: ReactNode; className?: string }) {
  return (
    <div className={`relative flex h-full flex-col overflow-hidden ${FIELD[who]} ${className}`}>
      <span aria-hidden className="mx-auto mt-3 h-2 w-10 rounded-full bg-night/85" />
      <div className="px-3 pt-3 sm:px-4">
        <div className="text-lg leading-tight font-medium tracking-tight sm:text-xl">{name}</div>
        {children && <div className="mt-0.5 text-sm">{children}</div>}
      </div>
      <Portrait who={who} className="mt-auto block w-full overflow-visible px-2 pt-3" />
    </div>
  );
}

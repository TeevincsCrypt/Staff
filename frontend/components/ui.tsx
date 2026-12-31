"use client";
import Link from "next/link";
import { ReactNode, useState } from "react";
import { JobDetail, JobState, safeUrl } from "@/lib/api";
import { Icon, IconName } from "./art";

const LABELS: Record<string, string> = {
  PENDING: "Waiting", RUNNING: "Working", AWAITING_APPROVAL: "Needs approval", APPROVED: "Delivering", COMPLETED: "Completed",
  FAILED: "Failed", CANCELLED: "Cancelled", PENDING_APPROVAL: "Needs approval", REJECTED: "Rejected", EXPIRED: "Expired",
  connected: "Connected", not_connected: "Not connected", restricted: "No access", error: "Problem", demo: "Sample data",
  unchecked: "Not checked", working: "Working", idle: "Ready", not_set_up: "Not set up", off: "Off",
};

export function Status({ value, label }: { value: string; label?: string }) {
  const dot = ["AWAITING_APPROVAL", "PENDING_APPROVAL", "demo"].includes(value) ? "bg-sun" : ["FAILED", "error"].includes(value) ? "bg-red"
    : ["RUNNING", "working", "APPROVED"].includes(value) ? "bg-plum working" : ["COMPLETED", "connected", "idle"].includes(value) ? "bg-plum" : "border border-soft";
  return (
    <span className="inline-flex items-center gap-2 bg-card px-2.5 py-1 text-sm font-medium whitespace-nowrap text-ink">
      <span aria-hidden className={`size-2 rounded-full ${dot}`} />
      {label ?? LABELS[value] ?? value}
    </span>
  );
}

export function Page({ title, lead, action, children }: { title: string; lead?: ReactNode; action?: ReactNode; children: ReactNode }) {
  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-8 sm:py-10">
      <header className="mb-8 flex flex-wrap items-end justify-between gap-x-8 gap-y-4 border-b border-line pb-6">
        <div className="min-w-0 max-w-2xl">
          <h1 className="text-4xl leading-[1.05] text-balance break-words sm:text-5xl">{title}</h1>
          {lead && <div className="mt-3 text-[17px] text-soft">{lead}</div>}
        </div>
        {action}
      </header>
      {children}
    </div>
  );
}

export function Section({ title, action, children }: { title: string; action?: ReactNode; children: ReactNode }) {
  return (
    <section className="mt-10 first:mt-0">
      <div className="mb-4 flex items-center justify-between gap-4"><h2 className="text-2xl">{title}</h2>{action}</div>
      {children}
    </section>
  );
}

export const Empty = ({ children }: { children: ReactNode }) => <p className="border border-dashed border-line px-5 py-8 text-soft">{children}</p>;

export const Problem = ({ children }: { children: ReactNode }) => (
  <p role="alert" className="my-4 flex gap-3 bg-sand px-4 py-3"><span aria-hidden className="mt-2 size-2 shrink-0 rounded-full bg-red" /><span className="min-w-0 break-words">{children}</span></p>
);

export function Loading({ error }: { error: string | null }) {
  return error ? <Problem>{error}</Problem> : <p className="py-8 text-soft">Loading. A sleeping Sprite takes a moment to wake.</p>;
}

export function Out({ href, children }: { href?: string; children: ReactNode }) {
  const url = safeUrl(href);
  return url ? <a className="link" href={url} target="_blank" rel="noreferrer noopener">{children}</a> : <>{children}</>;
}

export const TextLink = ({ href, children }: { href: string; children: ReactNode }) => (
  <Link href={href} className="text-sm font-medium link">{children}</Link>
);

export function CopyButton({ text }: { text: string }) {
  const [label, setLabel] = useState("Copy");
  return (
    <button className="btn min-h-9 px-3 text-sm" onClick={async () => {
      try { await navigator.clipboard.writeText(text); setLabel("Copied"); } catch { setLabel("Select the text to copy it"); }
      setTimeout(() => setLabel("Copy"), 2000);
    }}>{label}</button>
  );
}

/** Runs one action at a time and keeps its error next to the button that caused it. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const run = async (work: () => Promise<unknown>) => {
    setBusy(true); setError(null);
    try { await work(); return true; } catch (e) { setError((e as Error).message); return false; } finally { setBusy(false); }
  };
  return { busy, error, run };
}

type Stop = { name: string; icon: IconName; what: string; note: string; state: "done" | "now" | "you" | "next" | "bad" };

function stops(job: JobDetail): Stop[] {
  const over: JobState[] = ["FAILED", "CANCELLED"];
  const desk = (name: string, icon: IconName, what: string, worker: string, kinds: string[], idle: string): Stop => {
    const base = { name, icon, what };
    const tasks = job.tasks.filter((t) => t.worker === worker && kinds.includes(t.kind));
    const last = tasks.at(-1);
    if (!last) return { ...base, note: over.includes(job.state) ? "Not reached" : idle, state: "next" };
    if (tasks.some((t) => t.state === "FAILED")) return { ...base, note: "Could not finish", state: "bad" };
    const place = tasks.find((t) => t.runner?.sprite)?.runner?.sprite ?? (job.mode === "demo" ? "Sample data" : "Local service");
    return last.state === "COMPLETED" ? { ...base, note: place, state: "done" } : { ...base, note: "Working now", state: "now" };
  };
  const approval = job.approval?.status;
  const sent = job.approval?.actions ?? [];
  const you = { name: "You", icon: "approvals" as const, what: "Read it, then approve or reject." };
  const out = { name: "Delivered", icon: "box" as const, what: "Saves files and memories." };
  const voice = desk("Presenter", "voice", "Reads the report aloud.", "presenter", ["speech"], "Recorded");
  if (job.deliverables.some((d) => d.kind === "audio")) voice.state = "done";
  const spoken = voice.state !== "next";
  return [
    desk("Coordinator", "plan", "Plans the job and recalls memories.", "coordinator", ["plan", "recall"], "Up next"),
    desk("Researcher", "search", "Searches the web, checks quotes.", "researcher", ["research"], "Waiting"),
    desk("Editor", "pen", "Writes from the findings only.", "editor", ["draft"], "Waiting"),
    ...(spoken ? [voice] : []),
    !approval ? { ...you, note: "Later", state: "next" }
      : approval === "PENDING_APPROVAL" ? { ...you, note: "Your decision", state: "you" }
      : { ...you, note: approval === "APPROVED" ? "Approved" : approval === "REJECTED" ? "Rejected" : "Expired", state: approval === "APPROVED" ? "done" : "bad" },
    job.state === "COMPLETED" && approval ? { ...out, note: job.mode === "demo" || job.source === "guest" ? "Simulated" : [...new Set(sent.map((a) => a.connector === "box" ? "Box" : "Pinecone"))].join(" and "), state: "done" }
      : job.state === "APPROVED" ? (sent.some((a) => a.status === "FAILED") ? { ...out, note: "Still waiting", state: "bad" } : { ...out, note: "Sending now", state: "now" })
      : { ...out, note: "Only after approval", state: "next" },
  ];
}

function Tile({ stop }: { stop: Stop }) {
  const look = { done: "border-ink bg-sand", now: "border-plum bg-plum text-milk", you: "border-night bg-sun text-night", bad: "border-ink bg-card", next: "border-line bg-paper text-soft" }[stop.state];
  return (
    <span className={`relative grid size-11 shrink-0 place-items-center border ${look}`}>
      <Icon name={stop.icon} className={`size-5 ${stop.state === "now" ? "working" : ""}`} />
      {(stop.state === "done" || stop.state === "bad") && (
        <span aria-hidden className={`absolute -bottom-2 left-1/2 grid size-4 -translate-x-1/2 place-items-center rounded-full border border-night text-[10px] font-bold ${stop.state === "done" ? "bg-plum text-milk" : "bg-red text-milk"}`}>{stop.state === "done" ? "✓" : "!"}</span>
      )}
    </span>
  );
}

/** The handoff between desks: where this job is, and which Sprite did each part. `tall` adds descriptions. */
export function DeskLine({ job, tall = false }: { job: JobDetail; tall?: boolean }) {
  const all = stops(job);
  const done = all.filter((s) => s.state === "done").length;
  return (
    <>
      {tall && (
        <div className="mb-6 flex items-center gap-3">
          <div className="h-1.5 flex-1 bg-sand" role="progressbar" aria-label="Steps finished" aria-valuemin={0} aria-valuemax={all.length} aria-valuenow={done}><div className="h-full bg-plum transition-[width]" style={{ width: `${(done / all.length) * 100}%` }} /></div>
          <span className="text-sm font-medium tabular-nums">{done} of {all.length}</span>
        </div>
      )}
      <ol className={tall ? "" : `grid ${all.length > 5 ? "sm:grid-cols-6" : "sm:grid-cols-5"}`} aria-label="Progress">
        {all.map((s, i) => (
          <li key={s.name} className={`relative flex gap-4 pb-5 last:pb-0 ${tall ? "items-center" : "sm:block sm:pr-4 sm:pb-0"}`}>
            {i < all.length - 1 && <span aria-hidden className={`absolute left-[21px] w-0.5 ${tall ? "top-[calc(50%+0.75rem)] h-1/2" : "top-11 h-[calc(100%-2.75rem)] sm:top-[21px] sm:left-11 sm:h-0.5 sm:w-[calc(100%-2.75rem)]"} ${all[i + 1].state === "next" ? "bg-line" : "bg-plum"}`} />}
            <Tile stop={s} />
            <div className={`min-w-0 flex-1 ${tall ? "grid gap-x-6 sm:grid-cols-[9rem_minmax(0,1fr)_auto] sm:items-center" : "sm:mt-4"}`}>
              <div className={`text-[17px] font-medium ${s.state === "next" ? "text-soft" : ""}`}>{s.name}</div>
              {tall && <div className="hidden text-sm text-soft sm:block">{s.what}</div>}
              <div className={`text-sm break-words ${s.state === "you" ? "font-medium" : "text-soft"}`}>{s.note}</div>
            </div>
          </li>
        ))}
      </ol>
    </>
  );
}

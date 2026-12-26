"use client";
import Link from "next/link";
import { ReactNode, useState } from "react";
import { JobDetail, JobState, safeUrl } from "@/lib/api";

const LABELS: Record<string, string> = {
  PENDING: "Waiting", RUNNING: "Working", AWAITING_APPROVAL: "Needs approval", APPROVED: "Delivering", COMPLETED: "Completed",
  FAILED: "Failed", CANCELLED: "Cancelled", PENDING_APPROVAL: "Needs approval", REJECTED: "Rejected", EXPIRED: "Expired",
  connected: "Connected", not_connected: "Not connected", restricted: "No access", error: "Problem", demo: "Sample data",
  unchecked: "Not checked", working: "Working", idle: "Ready", not_set_up: "Not set up",
};

export function Status({ value, label }: { value: string; label?: string }) {
  const you = ["AWAITING_APPROVAL", "PENDING_APPROVAL"].includes(value);
  const bad = ["FAILED", "error"].includes(value);
  const busy = ["RUNNING", "working"].includes(value);
  return (
    <span className={`inline-flex items-center gap-2 whitespace-nowrap text-sm font-medium ${you ? "text-you" : bad ? "text-bad" : busy ? "" : "text-soft"}`}>
      <span aria-hidden className={`size-2 rounded-full bg-current ${busy ? "working" : ""}`} />
      {label ?? LABELS[value] ?? value}
    </span>
  );
}

export function Page({ title, lead, action, children }: { title: string; lead?: ReactNode; action?: ReactNode; children: ReactNode }) {
  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-8 sm:py-12">
      <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0 max-w-2xl">
          <h1 className="text-3xl font-semibold leading-tight tracking-tight text-balance break-words sm:text-4xl">{title}</h1>
          {lead && <div className="mt-2 text-soft">{lead}</div>}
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
      <div className="mb-3 flex items-center justify-between gap-4">
        <h2 className="text-lg font-semibold">{title}</h2>{action}
      </div>
      {children}
    </section>
  );
}

export const Empty = ({ children }: { children: ReactNode }) => (
  <p className="rounded-xl border border-dashed border-line px-5 py-8 text-soft">{children}</p>
);

export const Problem = ({ children }: { children: ReactNode }) => (
  <p role="alert" className="my-4 rounded-lg border border-bad/40 px-4 py-3 text-bad">{children}</p>
);

export function Loading({ error }: { error: string | null }) {
  return error ? <Problem>{error}</Problem> : <p className="py-8 text-soft">Loading. A sleeping Sprite takes a moment to wake.</p>;
}

export function Out({ href, children }: { href?: string; children: ReactNode }) {
  const url = safeUrl(href);
  return url ? <a className="underline decoration-line underline-offset-4 hover:decoration-ink" href={url} target="_blank" rel="noreferrer noopener">{children}</a> : <>{children}</>;
}

export const TextLink = ({ href, children }: { href: string; children: ReactNode }) => (
  <Link href={href} className="text-sm font-medium underline decoration-line underline-offset-4 hover:decoration-ink">{children}</Link>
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

type Stop = { name: string; note: string; state: "done" | "now" | "you" | "next" | "bad" };

function stops(job: JobDetail): Stop[] {
  const over: JobState[] = ["FAILED", "CANCELLED"];
  const desk = (name: string, worker: string, kinds: string[], idle: string): Stop => {
    const tasks = job.tasks.filter((t) => t.worker === worker && kinds.includes(t.kind));
    const last = tasks.at(-1);
    if (!last) return { name, note: over.includes(job.state) ? "Not reached" : idle, state: "next" };
    if (tasks.some((t) => t.state === "FAILED")) return { name, note: "Could not finish", state: "bad" };
    const place = tasks.find((t) => t.runner?.sprite)?.runner?.sprite ?? (job.mode === "demo" ? "Sample data" : "Local service");
    return last.state === "COMPLETED" ? { name, note: place, state: "done" } : { name, note: "Working now", state: "now" };
  };
  const approval = job.approval?.status;
  const sent = job.approval?.actions ?? [];
  return [
    desk("Coordinator", "coordinator", ["plan", "recall"], "Up next"),
    desk("Researcher", "researcher", ["research"], "Waiting"),
    desk("Editor", "editor", ["draft"], "Waiting"),
    !approval ? { name: "You", note: "Approve or reject", state: "next" }
      : approval === "PENDING_APPROVAL" ? { name: "You", note: "Your decision", state: "you" }
      : { name: "You", note: approval === "APPROVED" ? "Approved" : approval === "REJECTED" ? "Rejected" : "Expired", state: approval === "APPROVED" ? "done" : "bad" },
    job.state === "COMPLETED" && approval ? { name: "Delivered", note: job.mode === "demo" ? "Simulated" : [...new Set(sent.map((a) => a.connector === "box" ? "Box" : "Pinecone"))].join(" and "), state: "done" }
      : job.state === "APPROVED" ? (sent.some((a) => a.status === "FAILED") ? { name: "Delivered", note: "Still waiting", state: "bad" } : { name: "Delivered", note: "Sending now", state: "now" })
      : { name: "Delivered", note: "Only after approval", state: "next" },
  ];
}

/** The handoff between desks: where this job is, and which Sprite did each part. */
export function DeskLine({ job }: { job: JobDetail }) {
  return (
    <ol className="grid sm:grid-cols-5" aria-label="Progress">
      {stops(job).map((s, i, all) => (
        <li key={s.name} className="relative flex gap-4 pb-5 last:pb-0 sm:block sm:pb-0 sm:pr-4">
          {i < all.length - 1 && (
            <span aria-hidden className={`absolute left-[11px] top-6 h-[calc(100%-1.5rem)] w-0.5 sm:left-6 sm:top-[11px] sm:h-0.5 sm:w-[calc(100%-1.5rem)] ${all[i + 1].state === "next" ? "bg-line" : "bg-ink"}`} />
          )}
          <span aria-hidden className={`relative grid size-6 shrink-0 place-items-center rounded-full border-2 text-xs font-bold ${
            s.state === "done" ? "border-ink bg-ink text-paper" : s.state === "now" ? "border-ink bg-panel" : s.state === "you" ? "border-you bg-you text-panel"
              : s.state === "bad" ? "border-bad bg-panel text-bad" : "border-line bg-panel"}`}>
            {s.state === "done" ? "✓" : s.state === "now" ? <span className="working size-2.5 rounded-full bg-ink" /> : s.state === "bad" ? "!" : ""}
          </span>
          <div className="min-w-0 sm:mt-3">
            <div className={`font-semibold ${s.state === "next" ? "text-soft" : s.state === "you" ? "text-you" : ""}`}>{s.name}</div>
            <div className="text-sm text-soft break-words">{s.note}</div>
          </div>
        </li>
      ))}
    </ol>
  );
}

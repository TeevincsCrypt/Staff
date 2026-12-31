"use client";
import { useCallback, useEffect, useRef, useState } from "react";

export type JobState = "PENDING" | "RUNNING" | "AWAITING_APPROVAL" | "APPROVED" | "COMPLETED" | "FAILED" | "CANCELLED";
export type Runner = { platform?: string; sprite?: string; ref?: string } | null;
export type Job = {
  id: string; request: string; title: string | null; state: JobState; mode: string; source: string;
  error: string | null; created_at: string; started_at: string | null; finished_at: string | null;
};
export type Task = {
  id: string; job_id: string; step: string; worker: string; kind: string; objective: string; state: string;
  attempts: number; error: string | null; runner: Runner; started_at: string | null; finished_at: string | null; title?: string;
};
export type Event = { id: number; job_id: string; agent: string | null; kind: string; message: string; data: unknown; at: string; title?: string };
export type Action = {
  id: string; connector: string; operation: string; target: string; summary: string; status: string; error: string | null;
  payload: { content?: string; encoding?: string; research?: { text: string }[]; writing?: { text: string }[] } & Record<string, unknown>;
  result: { url?: string; simulated?: boolean } | null;
};
export type Approval = {
  id: string; job_id: string; summary: string; status: string; created_at: string; expires_at: string;
  decided_at: string | null; decided_via: string | null; reason: string | null; actions: Action[]; can_decide: boolean;
};
export type Deliverable = {
  id: string; job_id: string; kind: string; title: string; filename: string; mime: string; summary: string | null; created_at: string;
  approval: string | null; delivery: { status: string; error: string | null; url?: string; simulated?: boolean } | null;
};
export type Finding = {
  id: string; title: string; summary: string; kind: string; verified: boolean; confidence: number; evidence: string;
  event_date: string | null; sources: { title: string; url: string; published: string | null }[];
};
export type Research = {
  executive_summary: string; findings: Finding[]; opportunities: { title: string; why: string; finding_ids: string[] }[];
  unresolved_questions: string[]; content_angles: string[]; notes?: string[];
};
export type Draft = { format: string; title: string; text: string; finding_ids: string[]; rationale: string; flags: string[] };
export type JobDetail = Job & {
  tasks: Task[]; events: Event[]; approval: Approval | null; deliverables: Deliverable[];
  result: { research: Research | null; drafts: Draft[] } | null;
};
export type Health = { name: string; label: string; capability: string; optional: boolean; status: string; detail: string };
export type Agent = {
  id: string; name: string; role: string; status: "working" | "idle" | "off" | "not_set_up"; last_active: string | null;
  completed: number; failed: number; runner: Runner;
  current_task: { kind: string; objective: string; job_id: string; title: string | null } | null;
  last_check: { at: string; reachable: boolean; error?: string } | null; tasks?: Task[];
};
export type Profile = {
  id: string; name: string; tone: string; style: string; sentence_length: string; vocabulary: string;
  avoid: string[]; platform_notes: string; examples: string[];
};
export type Preferences = {
  profiles: Profile[]; active_profile: string; audio: "off" | "briefing" | "all";
  briefing: { enabled: boolean; time: string; timezone: string; request: string };
};
export type Schedule = {
  installed: boolean; detail?: string; enabled?: boolean; cron?: string; timezone?: string;
  next_run_at?: string | null; last_triggered_at?: string | null; last_exit_code?: number | null;
};

export type Session = {
  can_edit: boolean; mode: string; needs_password: boolean;
  /** What someone without the password may still do, or null when only the owner may start jobs. */
  guest: { limit: number; left: number } | null;
};

export class ApiError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method, ...(body !== undefined && { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
    });
  } catch {
    throw new ApiError("STAFF did not answer. Check your connection and try again.", 0);
  }
  const data = await response.json().catch(() => null);
  if (response.ok && data !== null) return data;
  if (response.status === 401) window.dispatchEvent(new CustomEvent("staff:signin"));
  const detail = data?.detail;
  throw new ApiError(
    Array.isArray(detail) ? detail.map((d) => `${d.loc?.slice(1).join(" ")}: ${d.msg}`).join(". ")
      : detail ?? (response.ok ? "Your Fly.io sign-in has ended. Reload this page." : `STAFF answered with an error (${response.status}).`),
    response.status);
}

/**
 * Loads data, and keeps reloading only while `busy` says work is happening. An idle page makes no
 * requests, which lets the Sprites go to sleep. Returning to the tab refreshes it.
 */
export function useData<T>(path: string | null, busy: (data: T) => boolean = () => false) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const busyRef = useRef(busy);
  busyRef.current = busy;
  const latest = useRef(0);

  const reload = useCallback(async () => {
    if (!path) return;
    const turn = ++latest.current;
    try {
      const next = await api<T>(path);
      if (turn === latest.current) { setData(next); setError(null); }
    } catch (e) {
      if (turn === latest.current) setError((e as Error).message);
    }
  }, [path]);

  useEffect(() => {
    setData(null);
    reload();
    const onFocus = () => document.visibilityState === "visible" && reload();
    document.addEventListener("visibilitychange", onFocus);
    window.addEventListener("staff:changed", reload);
    return () => {
      document.removeEventListener("visibilitychange", onFocus);
      window.removeEventListener("staff:changed", reload);
    };
  }, [reload]);

  useEffect(() => {
    if (!data || !busyRef.current(data)) return;
    const timer = setTimeout(() => document.visibilityState === "visible" && reload(), 2000);
    return () => clearTimeout(timer);
  }, [data, reload]);

  return { data, error, reload };
}

export const changed = () => window.dispatchEvent(new Event("staff:changed"));
export const delivering = (a: Approval | null) => !!a && a.status === "APPROVED" && a.actions.some((x) => x.status === "PENDING" || x.status === "EXECUTING");
export const isActive = (j: Job) => j.state === "PENDING" || j.state === "RUNNING";
export const jobName = (j: { title?: string | null; request?: string }) => j.title || j.request || "Untitled job";
export const time = (iso: string) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
export const when = (iso: string | null | undefined) => {
  if (!iso) return "Never";
  const date = new Date(iso);
  const today = date.toDateString() === new Date().toDateString();
  return today ? `Today, ${date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`
    : date.toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
};
export const seconds = (from: string | null, to: string | null) => {
  if (!from) return "";
  const s = Math.max(0, Math.round((new Date(to ?? Date.now()).getTime() - new Date(from).getTime()) / 1000));
  return s < 60 ? `${s}s` : `${Math.floor(s / 60)}m ${s % 60}s`;
};
/** Links come from web research, so only ordinary web addresses are ever made clickable. */
export const safeUrl = (url?: string) => (url && /^https?:\/\//i.test(url) ? url : undefined);

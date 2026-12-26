"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { DeskLine, Empty, Loading, Page, Problem, Section, Status, TextLink, useAction } from "@/components/ui";
import { Agent, api, Approval, changed, delivering, Event, Health, isActive, Job, JobDetail, jobName, time, useData, when } from "@/lib/api";

const EXAMPLES = [
  "Research today's biggest developments in the Solana ecosystem.",
  "Find three opportunities Web3 developers should know about, then write two X posts.",
  "Prepare a market intelligence briefing on stablecoin payments in Africa.",
  "Turn the most important AI tooling news this week into a thread.",
];

export default function Today() {
  const router = useRouter();
  const [request, setRequest] = useState("");
  const { busy, error, run } = useAction();
  const jobs = useData<Job[]>("/jobs?limit=20", (list) => list.some(isActive));
  const latest = jobs.data?.[0];
  const job = useData<JobDetail>(latest ? `/jobs/${latest.id}` : null, (j) => isActive(j) || delivering(j.approval));
  const working = !!jobs.data?.some(isActive);
  const agents = useData<Agent[]>("/agents", () => working);
  const activity = useData<Event[]>("/activity?limit=8", () => working);
  const approvals = useData<Approval[]>("/approvals", () => working);
  const connectors = useData<{ checked_at: string | null; connectors: Health[] }>("/connectors");
  const briefing = jobs.data?.find((j) => j.source === "schedule");
  const waiting = approvals.data?.length ?? 0;

  const start = () => run(async () => {
    const created = await api<Job>("/jobs", "POST", { request });
    changed();
    router.push(`/jobs/?id=${created.id}`);
  });

  return (
    <Page title="What should your staff work on today?">
      <form className="panel p-2" onSubmit={(e) => { e.preventDefault(); start(); }}>
        <label htmlFor="request" className="sr-only">Your request</label>
        <textarea id="request" rows={3} required minLength={8} maxLength={4000} value={request} onChange={(e) => setRequest(e.target.value)}
          placeholder="Describe what you want researched or written." className="block w-full resize-y rounded-lg bg-transparent px-3 py-2 text-lg" />
        <div className="flex items-center justify-between gap-4 p-1">
          <p className="pl-2 text-sm text-soft">Nothing is sent or saved outside STAFF until you approve it.</p>
          <button className="btn btn-main shrink-0" disabled={busy || request.trim().length < 8}>{busy ? "Starting" : "Start work"}</button>
        </div>
      </form>
      {error && <Problem>{error}</Problem>}
      <ul className="mt-3 grid gap-x-6 sm:grid-cols-2" aria-label="Example requests">
        {EXAMPLES.map((x) => (
          <li key={x}><button className="min-h-11 py-2 text-left text-sm text-soft hover:text-ink" onClick={() => { setRequest(x); document.getElementById("request")?.focus(); }}>{x}</button></li>
        ))}
      </ul>

      {!!waiting && (
        <Link href="/approvals/" className="mt-8 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-you-wash px-5 py-4 hover:underline">
          <span><strong className="text-you">{waiting === 1 ? "One delivery needs" : `${waiting} deliveries need`} your decision.</strong> {approvals.data![0].summary}</span>
          <span className="font-medium">Review</span>
        </Link>
      )}

      <div className="mt-10">
        <Section title={latest && isActive(latest) ? "Working now" : "Latest job"} action={!!jobs.data?.length && <TextLink href="/jobs/">All jobs</TextLink>}>
          {!jobs.data ? <Loading error={jobs.error} /> : !latest ? <Empty>No jobs yet. Your first one will show each desk it passes through here.</Empty> : (
            <div className="panel p-5 sm:p-6">
              <div className="mb-6 flex flex-wrap items-baseline justify-between gap-2">
                <Link href={`/jobs/?id=${latest.id}`} className="min-w-0 font-semibold hover:underline">{jobName(latest)}</Link>
                <Status value={job.data?.state ?? latest.state} />
              </div>
              {job.data && <DeskLine job={job.data} />}
              {job.data?.error && <p className="mt-4 text-sm text-bad">{job.data.error}</p>}
            </div>
          )}
        </Section>
      </div>

      <div className="cols mt-10 grid gap-10 md:grid-cols-2 [&>section]:mt-0">
        <Section title="Team" action={<TextLink href="/team/">Details</TextLink>}>
          <ul className="panel divide-y divide-line px-5">
            {agents.data?.map((a) => (
              <li key={a.id}>
                <Link href={`/team/?id=${a.id}`} className="flex min-h-14 items-center justify-between gap-4 py-2 hover:underline">
                  <span className="min-w-0"><span className="font-medium">{a.name}</span>
                    <span className="block truncate text-sm text-soft">{a.current_task ? a.current_task.title || a.current_task.objective : `Last active: ${when(a.last_active)}`}</span></span>
                  <Status value={a.status} />
                </Link>
              </li>
            ))}
          </ul>
          <h2 className="mb-3 mt-8 text-lg font-semibold">Morning briefing</h2>
          <p className="text-soft">{briefing ? <><Link className="text-ink underline decoration-line underline-offset-4" href={`/jobs/?id=${briefing.id}`}>{jobName(briefing)}</Link>, {when(briefing.created_at)}</> : "No briefing has run yet. It runs by itself at the time in Settings."}</p>
          <h2 className="mb-3 mt-8 text-lg font-semibold">Connected services</h2>
          <ul className="flex flex-wrap gap-x-5 gap-y-2">
            {connectors.data?.connectors.filter((c) => !c.optional || c.status !== "not_connected").map((c) => (
              <li key={c.name} title={c.detail}><Status value={c.status} label={c.status === "connected" ? c.label : `${c.label}: ${c.status.replace(/_/g, " ")}`} /></li>
            ))}
          </ul>
          {connectors.data && <p className="mt-2 text-sm text-soft">Last checked: {when(connectors.data.checked_at)}</p>}
        </Section>
        <Section title="Recent activity">
          {activity.data && !activity.data.length && <Empty>Activity appears here as your staff works.</Empty>}
          <ol className="space-y-3">
            {activity.data?.map((e) => (
              <li key={e.id} className="flex gap-4 text-[15px]">
                <time dateTime={e.at} className="shrink-0 pt-px text-sm tabular-nums text-soft">{time(e.at)}</time>
                <Link href={`/jobs/?id=${e.job_id}`} className="min-w-0 break-words hover:underline">{e.message}</Link>
              </li>
            ))}
          </ol>
        </Section>
      </div>
    </Page>
  );
}

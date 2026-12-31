"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Icon } from "@/components/art";
import { Badge } from "@/components/badge";
import { DeskLine, Empty, Loading, Problem, Status, TextLink, useAction } from "@/components/ui";
import { Agent, api, changed, delivering, Event, Health, isActive, Job, JobDetail, jobName, Preferences, Schedule, Session, time, useData, when } from "@/lib/api";

const EXAMPLES = [
  ["Solana today", "Research today's biggest developments in the Solana ecosystem."],
  ["Web3 opportunities", "Find three opportunities Web3 developers should know about, then write two X posts."],
  ["Payments briefing", "Prepare a market intelligence briefing on stablecoin payments in Africa."],
  ["AI tools thread", "Turn the most important AI tooling news this week into a thread."],
];

export default function Today() {
  const router = useRouter();
  const [request, setRequest] = useState("");
  const [hello, setHello] = useState("Hello");
  useEffect(() => { const h = new Date().getHours(); setHello(h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening"); }, []);
  const { busy, error, run } = useAction();
  const jobs = useData<Job[]>("/jobs?limit=20", (list) => list.some(isActive));
  const session = useData<Session>("/session");
  const guest = session.data && !session.data.can_edit ? session.data.guest : null;
  // The owner's page leads with the owner's own work.
  const latest = jobs.data?.find((j) => guest || j.source !== "guest");
  const job = useData<JobDetail>(latest ? `/jobs/${latest.id}` : null, (j) => isActive(j) || delivering(j.approval));
  const working = !!jobs.data?.some(isActive);
  const agents = useData<Agent[]>("/agents", () => working);
  const activity = useData<Event[]>("/activity?limit=6", () => working);
  const connectors = useData<{ checked_at: string | null; connectors: Health[] }>("/connectors");
  const settings = useData<Preferences & { schedule: Schedule }>("/settings");
  const briefing = jobs.data?.find((j) => j.source === "schedule");

  const start = () => run(async () => {
    const created = await api<Job>("/jobs", "POST", { request });
    changed();
    router.push(`/jobs/?id=${created.id}`);
  });

  return (
    <div className="mx-auto max-w-[90rem] lg:pt-6 lg:pl-6">
      <section className="panel grid grid-cols-1 gap-8 p-4 pt-7 sm:p-7 xl:grid-cols-[minmax(0,1fr)_minmax(0,38rem)] xl:pr-0">
        <div className="flex min-w-0 flex-col">
          <p className="text-[17px]">{hello}!</p>
          <h1 className="mt-3 max-w-[14ch] text-[40px] leading-[1.02] sm:text-[52px]">What should your staff work on today?</h1>
          <form className="mt-7 border border-line bg-card focus-within:border-ink" onSubmit={(e) => { e.preventDefault(); start(); }}>
            <label htmlFor="request" className="sr-only">Your request</label>
            <textarea id="request" rows={3} required minLength={8} maxLength={guest ? 500 : 4000} value={request} onChange={(e) => setRequest(e.target.value)}
              placeholder="Describe what you want researched or written." className="block w-full resize-y bg-transparent px-4 py-3 text-lg outline-none" />
            <div className="flex items-center justify-between gap-4 p-2 pl-4">
              <p className="text-sm text-soft">{guest ? "Free to try. No password needed." : "Nothing leaves STAFF until you approve it."}</p>
              <button className="btn btn-main" disabled={busy || guest?.left === 0 || request.trim().length < 8}>{busy ? "Starting" : "Start work"} <Icon name="out" /></button>
            </div>
          </form>
          {error && <Problem>{error}</Problem>}
          <ul className="mt-4 flex flex-wrap gap-2" aria-label="Example requests">
            {EXAMPLES.map(([label, text]) => <li key={label}><button className="min-h-10 border border-line px-3 text-sm hover:border-ink" title={text} onClick={() => { setRequest(text); document.getElementById("request")?.focus(); }}>{label}</button></li>)}
          </ul>
        </div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 sm:gap-3" aria-label="Your staff">
          {(agents.data ?? []).map((a) => (
            <Link key={a.id} href={`/team/?id=${a.id}`} className="min-h-56 transition-transform hover:-translate-y-1 sm:min-h-80">
              <Badge who={a.id} name={a.name}>{a.status === "working" ? <span className="working font-medium">Working now</span> : a.status === "idle" ? "Ready" : a.status === "off" ? "Off" : "Not set up"}</Badge>
            </Link>
          ))}
        </div>
      </section>

      <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1fr)_21rem]">
        <section className="min-w-0 border-line px-4 py-9 sm:px-7 xl:border-r">
          {!jobs.data ? <Loading error={jobs.error} /> : !latest ? <Empty>No jobs yet. Your first one will show each desk it passes through here.</Empty> : <>
            <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
              <div className="min-w-0"><p className="text-sm text-soft">{isActive(latest) ? "Working now" : "Latest job"}</p>
                <h2 className="mt-1 text-2xl"><Link href={`/jobs/?id=${latest.id}`} className="hover:underline">{jobName(latest)}</Link></h2></div>
              <TextLink href="/jobs/">All jobs</TextLink>
            </div>
            {job.data && <DeskLine job={job.data} tall />}
            {job.data?.error && <Problem>{job.data.error}</Problem>}
          </>}
          <h2 className="mt-12 mb-4 text-2xl">Recent activity</h2>
          {activity.data && !activity.data.length && <p className="text-soft">Activity appears here as your staff works.</p>}
          <ol className="border-t border-line">
            {activity.data?.map((e) => (
              <li key={e.id} className="flex gap-5 border-b border-line py-3">
                <time dateTime={e.at} className="shrink-0 text-sm leading-6 text-soft tabular-nums">{time(e.at)}</time>
                <Link href={`/jobs/?id=${e.job_id}`} className="min-w-0 break-words hover:underline">{e.message}</Link>
              </li>
            ))}
          </ol>
        </section>
        <aside className="border-t border-line px-4 py-9 sm:px-7 xl:border-t-0">
          <div className="mb-4 flex items-baseline justify-between"><h2 className="text-2xl">Scheduled</h2><TextLink href="/settings/">Change</TextLink></div>
          {settings.data && (
            <div className="panel p-4"><p className="font-medium">Morning briefing</p>
              <p className="mt-1 text-sm text-soft">{settings.data.schedule.enabled ? `Next: ${when(settings.data.schedule.next_run_at)}` : settings.data.schedule.installed ? "Paused" : "Not installed here"}</p>
              <div className="mt-4 text-right"><Status value={settings.data.schedule.enabled ? "connected" : "off"} label={settings.data.schedule.enabled ? "Every day" : "Off"} /></div></div>
          )}
          {briefing && (
            <Link href={`/jobs/?id=${briefing.id}`} className="panel mt-2 block border border-transparent p-4 hover:border-ink"><p className="font-medium break-words">{jobName(briefing)}</p>
              <p className="mt-1 text-sm text-soft">Last briefing: {when(briefing.created_at)}</p><div className="mt-4 text-right"><Status value={briefing.state} /></div></Link>
          )}
          <h2 className="mt-10 mb-4 text-2xl">Connected</h2>
          <ul className="border-t border-line">
            {connectors.data?.connectors.filter((c) => !c.optional || c.status !== "not_connected").map((c) => (
              <li key={c.name} className="flex items-center justify-between gap-3 border-b border-line py-2.5"><span className="min-w-0"><span className="font-medium">{c.label}</span><span className="block truncate text-sm text-soft">{c.detail}</span></span><Status value={c.status} /></li>
            ))}
          </ul>
          {connectors.data && <p className="mt-3 text-sm text-soft">Last checked: {when(connectors.data.checked_at)}</p>}
        </aside>
      </div>
    </div>
  );
}

"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { Badge } from "@/components/badge";
import { Empty, Loading, Page, Problem, Section, Status, TextLink, useAction } from "@/components/ui";
import { Agent, api, changed, seconds, Session, useData, when } from "@/lib/api";

const busy = (a: Agent) => a.status === "working";

function Team() {
  const { data, error } = useData<Agent[]>("/agents", (l) => l.some(busy));
  return (
    <Page title="Team" lead="Three agents, each on its own Fly.io Sprite, and a Presenter who works from the Coordinator’s.">
      {!data ? <Loading error={error} /> : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {data.map((a) => (
            <Link key={a.id} href={`/team/?id=${a.id}`} className="group flex flex-col">
              <div className="panel aspect-[4/5] p-4 pb-0 sm:p-6 sm:pb-0"><div className="h-full transition-transform group-hover:-translate-y-1"><Badge who={a.id} name={a.name}>{a.runner?.sprite ?? "Not seen yet"}</Badge></div></div>
              <div className="panel flex flex-1 flex-col p-4 sm:p-6">
                <div><Status value={a.status} /></div>
                <p className="mt-4 mb-5">{a.role}</p>
                <dl className="mt-auto space-y-2 border-t border-line pt-4 text-sm">
                  {[["Now", a.current_task ? a.current_task.title || a.current_task.objective : "Nothing assigned"], ["Last active", when(a.last_active)], ["Tasks", `${a.completed} finished, ${a.failed} failed`]].map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-4"><dt className="shrink-0 text-soft">{k}</dt><dd className="min-w-0 truncate text-right">{v}</dd></div>
                  ))}
                </dl>
              </div>
            </Link>
          ))}
        </div>
      )}
    </Page>
  );
}

function Member({ id }: { id: string }) {
  const { data: a, error } = useData<Agent>(`/agents/${encodeURIComponent(id)}`, busy);
  const session = useData<Session>("/session");
  const check = useAction();
  if (!a) return <Page title="Team"><Loading error={error} /></Page>;
  return (
    <Page title={a.name} lead={a.role} action={session.data?.can_edit && <button className="btn" disabled={check.busy} onClick={() => check.run(async () => { await api(`/agents/${a.id}/check`, "POST"); changed(); })}>{check.busy ? "Checking" : "Check now"}</button>}>
      {check.error && <Problem>{check.error}</Problem>}
      <div className="panel flex flex-wrap gap-x-10 gap-y-3 p-5">
        <Status value={a.status} />
        <span className="text-sm text-soft">Runs on <span className="text-ink">{a.runner?.sprite ?? "not seen yet"}</span></span>
        <span className="text-sm text-soft">{a.last_check ? (a.last_check.reachable ? `Answered a check: ${when(a.last_check.at)}` : <span className="text-bad">Did not answer: {a.last_check.error}</span>) : "Never checked"}</span>
      </div>
      {a.current_task && <p className="mt-5"><strong className="font-medium">Working on:</strong> <Link className="underline underline-offset-4" href={`/jobs/?id=${a.current_task.job_id}`}>{a.current_task.title || a.current_task.objective}</Link></p>}
      <div className="mt-10"><Section title="Recent work" action={<TextLink href="/team/">Whole team</TextLink>}>
        {a.tasks?.length ? <ul className="panel divide-y divide-line">{a.tasks.map((t) => (
          <li key={t.id}><Link href={`/jobs/?id=${t.job_id}`} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 px-5 py-3 hover:bg-card/60">
            <span className="min-w-0 flex-1 basis-60"><span className="block font-medium first-letter:uppercase">{t.kind === "factcheck" ? "fact-check" : t.kind}: {t.title || t.objective}</span>
              <span className="text-sm text-soft">{when(t.started_at)}, {seconds(t.started_at, t.finished_at)}{t.attempts > 1 ? `, ${t.attempts} tries` : ""}</span>
              {t.error && <span className="block text-sm text-bad">{t.error}</span>}</span><Status value={t.state} /></Link></li>
        ))}</ul> : <Empty>No work yet.</Empty>}
      </Section></div>
    </Page>
  );
}

function Route() {
  const id = useSearchParams().get("id");
  return id ? <Member key={id} id={id} /> : <Team />;
}
export default function TeamPage() { return <Suspense><Route /></Suspense>; }

"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ApprovalCard } from "@/components/approval";
import { CopyButton, DeskLine, Empty, Loading, Out, Page, Problem, Section, Status, TextLink, useAction } from "@/components/ui";
import { api, changed, delivering, isActive, Job, JobDetail, jobName, seconds, Session, time, useData, when } from "@/lib/api";
import { FileRow } from "../files/page";

const day = (s: string) => { const d = new Date(s); return isNaN(d.getTime()) ? s : d.toLocaleDateString([], { day: "numeric", month: "short", year: "numeric" }); };
const words = (s: string) => s.replace(/_/g, " ").replace(/^x\b/, "X");

function List() {
  const { data, error } = useData<Job[]>("/jobs", (l) => l.some(isActive));
  return (
    <Page title="Jobs" action={<Link href="/today/" className="btn btn-main">New job</Link>}>
      {!data ? <Loading error={error} /> : !data.length ? <Empty>No jobs yet.</Empty> : (
        <ul className="panel divide-y divide-line">
          {data.map((j) => (
            <li key={j.id}>
              <Link href={`/jobs/?id=${j.id}`} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 px-5 py-4 hover:bg-card/60">
                <span className="min-w-0 flex-1 basis-64"><span className="font-medium break-words">{jobName(j)}</span>
                  <span className="block text-sm text-soft">{when(j.created_at)}{j.source === "schedule" ? ", scheduled" : j.source === "guest" ? ", started by a visitor" : ""}{j.finished_at ? `, took ${seconds(j.started_at, j.finished_at)}` : ""}</span></span>
                <Status value={j.state} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Page>
  );
}

function Detail({ id }: { id: string }) {
  const { data: job, error } = useData<JobDetail>(`/jobs/${encodeURIComponent(id)}`, (j) => isActive(j) || delivering(j.approval));
  const session = useData<Session>("/session");
  const mine = session.data?.can_edit || job?.source === "guest";  // A visitor can only open their own.
  const act = useAction();
  if (!job) return <Page title="Job"><Loading error={error} /></Page>;
  const research = job.result?.research;
  const drafts = job.result?.drafts ?? [];
  const post = (path: string) => act.run(async () => { await api(`/jobs/${job.id}/${path}`, "POST"); changed(); });
  const stuck = job.state === "APPROVED" && job.approval?.actions.some((a) => a.status === "FAILED");

  return (
    <Page title={jobName(job)} lead={job.request !== jobName(job) ? job.request : undefined}
      action={isActive(job) && mine ? <button className="btn" disabled={act.busy} onClick={() => post("cancel")}>Cancel job</button>
        : stuck && mine ? <button className="btn btn-main" disabled={act.busy} onClick={() => post("retry-delivery")}>Try delivery again</button> : <Status value={job.state} />}>
      {act.error && <Problem>{act.error}</Problem>}
      {job.source === "guest" && <p className="mb-6 text-soft">This is a visitor’s job.{job.mode === "live" && " The research is real."} Approving it is practice: nothing goes to Box or memory, and the Presenter does not record it. Only this browser and the owner can open it.</p>}
      <div className="border border-line p-5 sm:p-6"><DeskLine job={job} /></div>
      {job.error && (job.state === "CANCELLED" ? <p className="mt-4 text-soft">{job.error}</p> : <Problem>{job.error}</Problem>)}

      {job.approval?.status === "PENDING_APPROVAL" && <div className="mt-10"><Section title="Needs your decision"><ApprovalCard approval={job.approval} /></Section></div>}

      {!!drafts.length && (
        <div className="mt-10"><Section title={drafts.length === 1 ? "Draft" : "Drafts"}>
          <div className="grid gap-5 md:grid-cols-2">
            {drafts.map((d, i) => (
              <article key={i} className={`panel flex flex-col p-5 ${d.text.length > 700 ? "md:col-span-2" : ""}`}>
                <div className="flex items-center justify-between gap-3 text-sm text-soft"><span>{words(d.format)}, {d.text.length} characters</span><CopyButton text={d.text} /></div>
                <p className="mt-3 whitespace-pre-wrap text-lg leading-snug break-words">{d.text}</p>
                <div className="mt-auto pt-4 text-sm text-soft">
                  {!!d.finding_ids.length && <p>Based on {d.finding_ids.map((f, n) => <span key={f}>{n > 0 && ", "}<a href={`#${f}`} className="link">{f}</a></span>)}</p>}
                  {d.rationale && <p className="mt-1">{d.rationale}</p>}
                  {d.flags.map((f) => <p key={f} className="mt-3 flex gap-2 font-medium text-ink"><span aria-hidden className="mt-1.5 size-2 shrink-0 rounded-full bg-sun" /><span className="min-w-0">{f}</span></p>)}
                </div>
              </article>
            ))}
          </div>
        </Section></div>
      )}

      {research && (
        <div className="mt-10"><Section title="Research">
          <p className="max-w-3xl text-lg leading-relaxed">{research.executive_summary}</p>
          {research.notes?.map((n) => <p key={n} className="mt-2 text-sm text-soft">{n}</p>)}
          <ol className="mt-6 divide-y divide-line border-y border-line">
            {research.findings.map((f) => (
              <li key={f.id} id={f.id} className="grid scroll-mt-28 gap-x-8 gap-y-3 py-5 md:grid-cols-[minmax(0,1fr)_16rem]">
                <div className="min-w-0"><h3 className="font-semibold"><span className="text-soft">{f.id}</span> {f.title}</h3><p className="mt-1">{f.summary}</p>
                  {f.evidence && <blockquote className="mt-3 border-l-2 border-line pl-4 text-[15px] text-soft">{f.evidence}</blockquote>}</div>
                <div className="text-sm text-soft">
                  <p className={f.verified ? "font-medium text-violet" : "font-medium text-bad"}>{f.verified ? "Quote found in the source" : "Quote not found in the source"}</p>
                  <p className="first-letter:uppercase">{f.kind}, {Math.round(f.confidence * 100)}% confidence</p>
                  {f.event_date && <p>Happened {f.event_date}</p>}
                  {f.sources.map((s) => <p key={s.url} className="mt-1 break-words"><Out href={s.url}>{s.title}</Out>{s.published && <span className="block">Published {day(s.published)}</span>}</p>)}
                </div>
              </li>
            ))}
          </ol>
          <div className="mt-8 grid gap-8 md:grid-cols-2">
            {!!research.opportunities.length && <div><h3 className="font-semibold">Opportunities</h3><ol className="mt-2 list-decimal space-y-3 pl-5">{research.opportunities.map((o) => <li key={o.title}><strong className="font-medium">{o.title}</strong><span className="block text-soft">{o.why} {o.finding_ids.length > 0 && `(${o.finding_ids.join(", ")})`}</span></li>)}</ol></div>}
            {!!research.unresolved_questions.length && <div><h3 className="font-semibold">Still unanswered</h3><ul className="mt-2 list-disc space-y-2 pl-5 text-soft">{research.unresolved_questions.map((q) => <li key={q}>{q}</li>)}</ul></div>}
          </div>
        </Section></div>
      )}

      {!!job.deliverables.length && <div className="mt-10"><Section title="Files"><ul className="panel divide-y divide-line">{job.deliverables.map((f) => <FileRow key={f.id} file={f} />)}</ul></Section></div>}
      {job.approval && job.approval.status !== "PENDING_APPROVAL" && <div className="mt-10"><Section title="Decision"><ApprovalCard approval={job.approval} /></Section></div>}

      <div className="mt-10"><Section title="Timeline" action={<TextLink href="/jobs/">All jobs</TextLink>}>
        <ol className="space-y-3">
          {job.events.map((e) => (
            <li key={e.id} className="flex gap-4"><time dateTime={e.at} className="shrink-0 text-sm leading-6 tabular-nums text-soft">{time(e.at)}</time>
              <div className="min-w-0 break-words">{e.message}
                {Array.isArray(e.data) && e.data.every((x) => typeof x === "string") && <ul className="mt-1 list-disc pl-5 text-sm text-soft">{(e.data as string[]).map((x) => <li key={x}>{x}</li>)}</ul>}</div></li>
          ))}
        </ol>
      </Section></div>

      {!!job.tasks.length && <details className="mt-10"><summary className="link min-h-11 font-medium">Task log, with the Sprite that ran each step</summary>
        <div className="overflow-x-auto"><table className="mt-2 w-full min-w-[34rem] text-left text-sm">
          <thead className="text-soft"><tr>{["Task", "Ran on", "Result", "Tries", "Took"].map((h) => <th key={h} className="border-b border-line py-2 pr-4 font-medium">{h}</th>)}</tr></thead>
          <tbody>{job.tasks.map((t) => <tr key={t.id}><td className="border-b border-line py-2 pr-4">{t.step}</td><td className="border-b border-line py-2 pr-4">{t.runner?.sprite ?? t.worker}</td><td className="border-b border-line py-2 pr-4"><Status value={t.state} /></td><td className="border-b border-line py-2 pr-4 tabular-nums">{t.attempts}</td><td className="border-b border-line py-2 tabular-nums">{seconds(t.started_at, t.finished_at)}</td></tr>)}</tbody>
        </table></div></details>}
    </Page>
  );
}

function Route() {
  const id = useSearchParams().get("id");
  return id ? <Detail key={id} id={id} /> : <List />;
}
export default function Jobs() { return <Suspense><Route /></Suspense>; }

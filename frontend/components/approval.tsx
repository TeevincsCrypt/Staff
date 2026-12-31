"use client";
import { useState } from "react";
import { api, Approval, changed, when } from "@/lib/api";
import { Out, Problem, Status, useAction } from "./ui";

const LINE: Record<string, string> = { PENDING: "Not sent", EXECUTING: "Sending", DONE: "Done", FAILED: "Failed", CANCELLED: "Not sent" };

export function ApprovalCard({ approval }: { approval: Approval }) {
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const { busy, error, run } = useAction();
  const open = approval.status === "PENDING_APPROVAL";
  const decide = (verb: "approve" | "reject") => run(async () => {
    await api(`/approvals/${approval.id}/${verb}`, "POST", verb === "reject" ? { reason: reason || null } : undefined);
    changed();
  });

  return (
    <article className={`panel overflow-hidden ${open ? "border-2 border-sun" : ""}`}>
      <header className="flex flex-wrap items-baseline justify-between gap-2 px-5 pt-5">
        <h3 className="min-w-0 text-xl font-medium break-words">{approval.summary}</h3>
        <Status value={approval.status === "APPROVED" ? "COMPLETED" : approval.status} label={approval.status === "APPROVED" ? "Approved" : undefined} />
      </header>
      <p className="px-5 pt-1 text-sm text-soft">
        {open ? `Requested ${when(approval.created_at)}. Expires ${when(approval.expires_at)}. No answer means nothing is sent.`
          : `Decided ${when(approval.decided_at)}${approval.reason ? `. Reason: ${approval.reason}` : ""}`}
      </p>
      <ul className="mt-4 divide-y divide-line border-t border-line">
        {approval.actions.map((a) => {
          const saved = [...(a.payload.research ?? []), ...(a.payload.writing ?? [])];
          return (
            <li key={a.id} className="px-5 py-1">
              <details>
                <summary className="flex min-h-12 flex-wrap items-center justify-between gap-x-4 py-2">
                  <span className="min-w-0"><span className="font-medium">{a.target}</span><span className="block text-sm text-soft break-words">{a.summary}</span></span>
                  <span className="text-sm">
                    {a.result?.simulated ? <span className="text-soft">Simulated</span> : a.result?.url ? <Out href={a.result.url}>Open in Box</Out>
                      : <span className={a.status === "FAILED" ? "text-bad" : "text-soft"}>{open ? "See exact content" : LINE[a.status] ?? a.status}</span>}
                  </span>
                </summary>
                {a.payload.content && a.payload.encoding !== "hex" && <pre className="mb-4 max-h-96 overflow-auto whitespace-pre-wrap bg-card p-4 font-sans text-sm break-words">{a.payload.content}</pre>}
                {a.payload.encoding === "hex" && <audio controls preload="none" src={`/api/deliverables/${a.payload.deliverable_id}`} aria-label="Spoken version" className="mb-4 h-11 w-full max-w-md" />}
                {!!saved.length && <ul className="mb-4 list-disc space-y-2 bg-card py-4 pl-9 pr-4 text-sm">{saved.map((s) => <li key={s.text}>{s.text}</li>)}</ul>}
              </details>
              {a.error && <p className="pb-3 text-sm text-bad">{a.error}</p>}
            </li>
          );
        })}
      </ul>
      {open && !approval.can_decide && <p className="border-t border-line px-5 py-4 text-soft">Only the owner of this STAFF can decide this one.</p>}
      {open && approval.can_decide && (
        <div className="border-t border-line bg-sun px-5 py-4 text-night">
          {rejecting ? (
            <form onSubmit={(e) => { e.preventDefault(); decide("reject"); }}>
              <label htmlFor={`reason-${approval.id}`} className="font-medium">Why? (optional)</label>
              <input id={`reason-${approval.id}`} className="field mt-1 border-night bg-milk text-night" maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />
              <div className="mt-3 flex flex-wrap gap-3">
                <button className="btn border-night bg-night text-milk" disabled={busy}>Reject and send nothing</button>
                <button type="button" className="btn border-transparent bg-transparent" onClick={() => setRejecting(false)}>Go back</button>
              </div>
            </form>
          ) : (
            <div className="flex flex-wrap gap-3">
              <button className="btn border-night bg-night text-milk hover:border-plum hover:bg-plum" disabled={busy} onClick={() => decide("approve")}>Approve {approval.actions.length === 1 ? "this action" : `all ${approval.actions.length} actions`}</button>
              <button className="btn border-night bg-transparent hover:bg-milk" disabled={busy} onClick={() => setRejecting(true)}>Reject</button>
            </div>
          )}
          {error && <Problem>{error}</Problem>}
        </div>
      )}
    </article>
  );
}

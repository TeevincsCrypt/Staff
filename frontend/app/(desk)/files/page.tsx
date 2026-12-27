"use client";
import Link from "next/link";
import { Empty, Loading, Out, Page } from "@/components/ui";
import { Deliverable, useData, when } from "@/lib/api";

const KIND: Record<string, string> = { report: "Research report", content: "Drafts", audio: "Spoken version" };

export const Player = ({ file }: { file: Deliverable }) => (
  <audio controls preload="none" src={`/api/deliverables/${file.id}`} aria-label={file.title} className="mt-3 h-11 w-full max-w-md" />
);

export function FileRow({ file }: { file: Deliverable }) {
  const d = file.delivery;
  const box = d?.simulated ? "Simulated" : d?.url ? <Out href={d.url}>Open in Box</Out> : d?.status === "FAILED" ? <span className="text-bad">Not in Box yet</span>
    : file.approval === "PENDING_APPROVAL" ? <span className="font-medium">Waiting for approval</span> : file.approval === "REJECTED" ? "Rejected, kept here" : file.approval === "EXPIRED" ? "Expired, kept here" : "Not in Box";
  return (
    <li className="grid gap-x-6 gap-y-2 px-5 py-4 sm:grid-cols-[minmax(0,1fr)_auto]">
      <div className="min-w-0">
        <Link href={`/jobs/?id=${file.job_id}`} className="font-medium break-words hover:underline">{file.title}</Link>
        <p className="text-sm text-soft">{KIND[file.kind] ?? file.kind}, {when(file.created_at)}</p>
        {file.mime.startsWith("audio/") && <Player file={file} />}
        {file.summary && !file.mime.startsWith("audio/") && <p className="mt-1 line-clamp-2 text-[15px]">{file.summary}</p>}
      </div>
      <div className="flex items-center gap-5 text-sm sm:justify-end">
        <span className="text-soft">{box}</span>
        <a href={`/api/deliverables/${file.id}`} download={file.filename} className="btn min-h-10 px-3 text-sm">Download</a>
      </div>
    </li>
  );
}

export default function Files() {
  const { data, error } = useData<Deliverable[]>("/deliverables");
  return (
    <Page title="Files" lead="Every report and draft your staff has finished. Copies stay here even when Box is unavailable.">
      {!data ? <Loading error={error} /> : data.length ? <ul className="panel divide-y divide-line">{data.map((f) => <FileRow key={f.id} file={f} />)}</ul> : <Empty>No files yet.</Empty>}
    </Page>
  );
}

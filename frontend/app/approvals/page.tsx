"use client";
import { ApprovalCard } from "@/components/approval";
import { Empty, Loading, Page, Section } from "@/components/ui";
import { Approval, delivering, useData } from "@/lib/api";

export default function Approvals() {
  const { data, error } = useData<Approval[]>("/approvals?status=all", (list) => list.some(delivering));
  const waiting = data?.filter((a) => a.status === "PENDING_APPROVAL") ?? [];
  const decided = data?.filter((a) => a.status !== "PENDING_APPROVAL") ?? [];
  return (
    <Page title="Approvals" lead="Your staff can prepare work, but only you can let it leave the building.">
      {!data ? <Loading error={error} /> : <>
        <Section title="Waiting for you">
          {waiting.length ? <div className="space-y-5">{waiting.map((a) => <ApprovalCard key={a.id} approval={a} />)}</div> : <Empty>Nothing needs your approval.</Empty>}
        </Section>
        {!!decided.length && <Section title="Decided"><div className="space-y-5">{decided.map((a) => <ApprovalCard key={a.id} approval={a} />)}</div></Section>}
      </>}
    </Page>
  );
}

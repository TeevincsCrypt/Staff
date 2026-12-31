"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { FormEvent, ReactNode, useEffect, useRef, useState } from "react";
import { api, Approval, changed, Session, useData } from "@/lib/api";
import { Icon, IconName } from "./art";
import { useAction } from "./ui";

const NAV: [string, string, IconName][] = [
  ["/today/", "Today", "today"], ["/jobs/", "Jobs", "jobs"], ["/approvals/", "Approvals", "approvals"],
  ["/files/", "Files", "files"], ["/team/", "Team", "team"], ["/settings/", "Settings", "settings"],
];

export function Shell({ children }: { children: ReactNode }) {
  const path = usePathname();
  const session = useData<Session>("/session");
  const approvals = useData<Approval[]>("/approvals");
  const waiting = approvals.data?.filter((a) => a.can_decide).length ?? 0;
  const dialog = useRef<HTMLDialogElement>(null);
  const [password, setPassword] = useState("");
  const { busy, error, run } = useAction();
  const first = !!session.data?.needs_password;
  const guest = session.data && !session.data.can_edit ? session.data.guest : null;
  const ask = first ? "Set your password" : guest ? "Owner sign in" : "Sign in";

  useEffect(() => {
    const open = () => { if (!dialog.current?.open) dialog.current?.showModal(); };
    window.addEventListener("staff:signin", open);
    return () => window.removeEventListener("staff:signin", open);
  }, []);

  const signIn = async (e: FormEvent) => {
    e.preventDefault();
    // A plain fetch: a wrong password must not reopen this same dialog.
    if (await run(async () => {
      const r = await fetch(first ? "/api/session/setup" : "/api/session", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ password }) });
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail ?? "Sign-in failed. Try again.");
    })) { setPassword(""); dialog.current?.close(); changed(); }
  };

  const account = session.data && (session.data.can_edit
    ? <button className="link min-h-11 text-sm text-soft" onClick={() => api("/session", "DELETE").then(changed)}>Sign out</button>
    : <button className="btn min-h-10 px-3 text-sm" onClick={() => dialog.current?.showModal()}>{ask}</button>);

  return (
    <div className="lg:flex">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-30 focus:bg-card focus:p-3">Skip to content</a>
      <header className="flex items-center justify-between border-b border-line px-4 py-2 lg:sticky lg:top-0 lg:h-dvh lg:w-60 lg:shrink-0 lg:flex-col lg:items-stretch lg:justify-start lg:overflow-y-auto lg:border-r lg:border-b-0 lg:p-6">
        <Link href="/" className="text-[28px] leading-tight font-medium tracking-[-0.05em]">STAFF</Link>
        <nav aria-label="Main" className="fixed inset-x-0 bottom-0 z-10 grid grid-cols-6 border-t border-line bg-paper pb-[env(safe-area-inset-bottom)] lg:static lg:mt-10 lg:block lg:border-0 lg:pb-0">
          {NAV.map(([href, label, icon]) => {
            const here = path.startsWith(href.slice(0, -1));
            return (
              <Link key={href} href={href} aria-current={here ? "page" : undefined}
                className={`relative flex min-h-14 flex-col items-center justify-center gap-1 text-xs lg:min-h-12 lg:flex-row lg:justify-start lg:gap-4 lg:text-base ${here ? "font-semibold" : "text-soft hover:text-ink"}`}>
                <span className={`grid size-7 place-items-center lg:size-8 ${here ? "bg-plum text-milk" : "text-violet"}`}><Icon name={icon} className="size-[18px]" /></span>
                {label}
                {icon === "approvals" && waiting > 0 && <span className="absolute top-1 left-1/2 ml-2 min-w-5 rounded-full border border-night bg-sun px-1 text-center text-xs leading-[18px] font-semibold text-night lg:static lg:ml-auto">{waiting}</span>}
              </Link>
            );
          })}
        </nav>
        {waiting > 0 && !path.startsWith("/approvals") && (
          <div className="relative mt-auto hidden bg-sun px-4 pt-10 pb-4 text-night lg:block">
            <span aria-hidden className="absolute -top-6 left-1/2 grid size-12 -translate-x-1/2 place-items-center rounded-full border border-night bg-milk"><Icon name="approvals" className="size-6" /></span>
            <p className="text-center text-2xl leading-[1.1] tracking-tight">{waiting === 1 ? "One delivery needs" : `${waiting} deliveries need`} your yes</p>
            <Link href="/approvals/" className="mt-4 flex min-h-11 items-center justify-between bg-milk px-3 text-[15px] font-medium hover:bg-white">Review <Icon name="out" /></Link>
          </div>
        )}
        <div className={waiting > 0 && !path.startsWith("/approvals") ? "lg:mt-4" : "lg:mt-auto"}>{account}</div>
      </header>
      <main id="main" className="min-w-0 flex-1 pb-20 lg:pb-0">
        {session.data?.mode === "demo" && <p className="bg-sun px-4 py-2 text-center font-medium text-night">Demo mode. Everything here is sample data and nothing is sent anywhere.</p>}
        {guest && (
          <p className="border-b border-line bg-sand px-4 py-2.5 text-center text-[15px]">
            <strong className="font-semibold">You are visiting.</strong> {guest.left > 0
              ? <>Give the staff a job: {guest.left} left today. Your approvals are practice, so nothing is sent.</>
              : <>Today’s visitor jobs are used up. You can still open the finished ones.</>}
          </p>
        )}
        {children}
      </main>
      <dialog ref={dialog} aria-labelledby="signin-title" className="m-auto w-[min(27rem,calc(100vw-2rem))] border border-ink bg-paper p-7 text-ink backdrop:bg-black/50">
        <form onSubmit={signIn}>
          <h2 id="signin-title" className="text-3xl leading-tight">{first ? "Choose your STAFF password" : guest ? "This part is for the owner" : "Sign in to make changes"}</h2>
          <p className="mt-2 text-soft">{first ? "At least 10 characters. You will need it to start jobs, approve deliveries and change settings." : guest ? "Settings, service checks and real deliveries belong to the owner. You do not need a password to start your own job from Today." : "Starting jobs, approving and editing settings need the STAFF password."}</p>
          <label htmlFor="password" className="mt-6 block font-medium">Password</label>
          <input id="password" type="password" autoComplete={first ? "new-password" : "current-password"} minLength={first ? 10 : undefined} required className="field mt-1" value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <p role="alert" className="mt-2 text-bad">{error}</p>}
          <div className="mt-6 flex justify-end gap-3">
            <button type="button" className="btn" onClick={() => dialog.current?.close()}>Cancel</button>
            <button className="btn btn-main" disabled={busy}>{first ? "Save password" : "Sign in"}</button>
          </div>
        </form>
      </dialog>
    </div>
  );
}

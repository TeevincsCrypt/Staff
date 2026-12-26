"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { FormEvent, ReactNode, useEffect, useRef, useState } from "react";
import { api, Approval, changed, useData } from "@/lib/api";
import { useAction } from "./ui";

const NAV = [["/", "Today"], ["/jobs/", "Jobs"], ["/approvals/", "Approvals"], ["/files/", "Files"], ["/team/", "Team"], ["/settings/", "Settings"]];

export function Shell({ children }: { children: ReactNode }) {
  const path = usePathname();
  const session = useData<{ can_edit: boolean; mode: string; needs_password: boolean }>("/session");
  const approvals = useData<Approval[]>("/approvals");
  const waiting = approvals.data?.length ?? 0;
  const dialog = useRef<HTMLDialogElement>(null);
  const [password, setPassword] = useState("");
  const { busy, error, run } = useAction();

  useEffect(() => {
    const open = () => { if (!dialog.current?.open) dialog.current?.showModal(); };
    window.addEventListener("staff:signin", open);
    return () => window.removeEventListener("staff:signin", open);
  }, []);

  const first = !!session.data?.needs_password;
  const signIn = async (e: FormEvent) => {
    e.preventDefault();
    // A plain fetch: a wrong password must not reopen this same dialog.
    if (await run(async () => {
      const r = await fetch(first ? "/api/session/setup" : "/api/session", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ password }) });
      if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail ?? "Sign-in failed. Try again.");
    })) { setPassword(""); dialog.current?.close(); changed(); }
  };

  return (
    <div className="lg:flex">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-20 focus:bg-panel focus:p-3">Skip to content</a>
      <header className="sticky top-0 z-10 border-b border-line bg-paper lg:h-dvh lg:w-56 lg:shrink-0 lg:border-b-0 lg:border-r">
        <div className="flex h-full flex-col px-4 pt-3 lg:px-5 lg:py-8">
          <div className="flex items-baseline justify-between lg:block">
            <Link href="/" className="text-xl font-bold tracking-tight">STAFF</Link>
            <p className="text-sm text-soft lg:mt-1">Your personal AI department</p>
          </div>
          <nav aria-label="Main" className="-mx-4 mt-1 flex overflow-x-auto px-2 lg:mx-0 lg:mt-8 lg:flex-col lg:gap-1 lg:overflow-visible lg:px-0">
            {NAV.map(([href, label]) => {
              const here = href === "/" ? path === "/" : path.startsWith(href.slice(0, -1));
              return (
                <Link key={href} href={href} aria-current={here ? "page" : undefined}
                  className={`flex min-h-11 shrink-0 items-center gap-2 border-b-2 px-3 text-[15px] lg:-mx-3 lg:rounded-lg lg:border-0 ${here ? "border-ink font-semibold lg:bg-sunk" : "border-transparent text-soft hover:text-ink"}`}>
                  {label}
                  {label === "Approvals" && waiting > 0 && <span className="min-w-5 rounded-full bg-you px-1.5 text-center text-xs font-bold leading-5 text-panel">{waiting}</span>}
                </Link>
              );
            })}
          </nav>
          {session.data && (
            <div className="hidden text-sm text-soft lg:mt-auto lg:block">
              {session.data.can_edit
                ? <button className="min-h-11 underline decoration-line underline-offset-4" onClick={() => api("/session", "DELETE").then(changed)}>Sign out</button>
                : <button className="btn w-full" onClick={() => dialog.current?.showModal()}>{first ? "Set your password" : "Sign in to make changes"}</button>}
            </div>
          )}
        </div>
      </header>
      <main id="main" className="min-w-0 flex-1">
        {session.data?.mode === "demo" && (
          <p className="bg-you px-4 py-2 text-center font-semibold text-panel">Demo mode. Everything here is sample data and nothing is sent anywhere.</p>
        )}
        {session.data && !session.data.can_edit && (
          <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-2 text-sm lg:hidden">
            <span className="text-soft">You can look, not change.</span>
            <button className="min-h-11 font-medium underline underline-offset-4" onClick={() => dialog.current?.showModal()}>{first ? "Set your password" : "Sign in"}</button>
          </div>
        )}
        {children}
      </main>
      <dialog ref={dialog} aria-labelledby="signin-title" className="m-auto w-[min(26rem,calc(100vw-2rem))] rounded-xl border border-line bg-panel p-6 text-ink backdrop:bg-black/50">
        <form onSubmit={signIn}>
          <h2 id="signin-title" className="text-xl font-semibold">{first ? "Choose your STAFF password" : "Sign in to make changes"}</h2>
          <p className="mt-1 text-soft">{first ? "At least 10 characters. You will need it to start jobs, approve deliveries and change settings." : "Starting jobs, approving and editing settings need the STAFF password."}</p>
          <label htmlFor="password" className="mt-5 block font-medium">Password</label>
          <input id="password" type="password" autoComplete={first ? "new-password" : "current-password"} minLength={first ? 10 : undefined} required className="field mt-1" value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <p role="alert" className="mt-2 text-bad">{error}</p>}
          <div className="mt-5 flex justify-end gap-3">
            <button type="button" className="btn" onClick={() => dialog.current?.close()}>Cancel</button>
            <button className="btn btn-main" disabled={busy}>{first ? "Save password" : "Sign in"}</button>
          </div>
        </form>
      </dialog>
    </div>
  );
}

"use client";
import { ReactNode, useEffect, useState } from "react";
import { Loading, Page, Problem, Section, Status, useAction } from "@/components/ui";
import { api, changed, Health, Preferences, Profile, Schedule, Session, useData, when } from "@/lib/api";

const TEXT: [keyof Profile, string, string][] = [
  ["tone", "Tone", "How it should sound"], ["style", "Style", "How a piece is built"], ["sentence_length", "Sentence length", ""],
  ["vocabulary", "Vocabulary", ""], ["platform_notes", "Platform notes", "Rules for X, newsletters and so on"],
];
const lines = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);

function Field({ id, label, hint, children }: { id: string; label: string; hint?: string; children: ReactNode }) {
  return <div><label htmlFor={id} className="font-medium">{label}</label>{hint && <p className="text-sm text-soft">{hint}</p>}<div className="mt-1.5">{children}</div></div>;
}

function Form({ saved, schedule, locked }: { saved: Preferences; schedule: Schedule; locked: boolean }) {
  const [prefs, setPrefs] = useState(saved);
  const [avoid, setAvoid] = useState<Record<string, string>>({});
  const [examples, setExamples] = useState<Record<string, string>>({});
  const [done, setDone] = useState(false);
  const { busy, error, run } = useAction();
  const profile = prefs.profiles.find((p) => p.id === prefs.active_profile)!;
  const edit = (change: Partial<Profile>) => { setDone(false); setPrefs({ ...prefs, profiles: prefs.profiles.map((p) => (p.id === profile.id ? { ...p, ...change } : p)) }); };
  const brief = (change: Partial<Preferences["briefing"]>) => { setDone(false); setPrefs({ ...prefs, briefing: { ...prefs.briefing, ...change } }); };
  const add = () => {
    const id = `profile-${Date.now().toString(36)}`;
    setPrefs({ ...prefs, active_profile: id, profiles: [...prefs.profiles, { ...profile, id, name: "New profile" }] });
  };
  const zones = Intl.supportedValuesOf("timeZone");

  return (
    <form onSubmit={(e) => { e.preventDefault(); run(async () => { await api("/settings", "PUT", prefs); setDone(true); changed(); }); }}>
      <fieldset disabled={locked} className="contents">
      <Section title="Writing style">
        <div className="panel space-y-6 p-5 sm:p-6">
          <div className="flex flex-wrap items-end gap-3">
            <div className="min-w-0 flex-1 basis-56"><Field id="active" label="Profile the Editor uses">
              <select id="active" className="field" value={prefs.active_profile} onChange={(e) => { setDone(false); setPrefs({ ...prefs, active_profile: e.target.value }); }}>
                {prefs.profiles.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select></Field></div>
            {prefs.profiles.length < 10 && <button type="button" className="btn" onClick={add}>Copy as new profile</button>}
            {prefs.profiles.length > 1 && <button type="button" className="btn" onClick={() => { const left = prefs.profiles.filter((p) => p.id !== profile.id); setPrefs({ ...prefs, profiles: left, active_profile: left[0].id }); }}>Remove</button>}
          </div>
          <Field id="name" label="Name"><input id="name" className="field" required maxLength={60} value={profile.name} onChange={(e) => edit({ name: e.target.value })} /></Field>
          {TEXT.map(([key, label, hint]) => (
            <Field key={key} id={key} label={label} hint={hint}><textarea id={key} rows={key === "style" ? 3 : 2} className="field" value={profile[key] as string} onChange={(e) => edit({ [key]: e.target.value })} /></Field>
          ))}
          <Field id="avoid" label="Words and phrases to avoid" hint="One per line. Drafts that use them go back to the Editor.">
            <textarea id="avoid" rows={5} className="field" value={avoid[profile.id] ?? profile.avoid.join("\n")} onChange={(e) => { setAvoid({ ...avoid, [profile.id]: e.target.value }); edit({ avoid: lines(e.target.value) }); }} /></Field>
          <Field id="examples" label="Writing you like" hint="One example per line. The Editor follows the style, never the facts.">
            <textarea id="examples" rows={5} className="field" value={examples[profile.id] ?? profile.examples.join("\n")} onChange={(e) => { setExamples({ ...examples, [profile.id]: e.target.value }); edit({ examples: lines(e.target.value) }); }} /></Field>
        </div>
      </Section>
      <Section title="Morning briefing">
        <div className="panel space-y-6 p-5 sm:p-6">
          <label className="flex min-h-11 items-center gap-3 font-medium"><input type="checkbox" className="size-5 accent-plum" checked={prefs.briefing.enabled} onChange={(e) => brief({ enabled: e.target.checked })} />Run every day</label>
          <div className="grid gap-6 sm:grid-cols-2">
            <Field id="time" label="Time"><input id="time" type="time" required className="field" value={prefs.briefing.time} onChange={(e) => brief({ time: e.target.value })} /></Field>
            <Field id="zone" label="Time zone"><select id="zone" className="field" value={prefs.briefing.timezone} onChange={(e) => brief({ timezone: e.target.value })}>
              {[...new Set([prefs.briefing.timezone, ...zones])].map((z) => <option key={z}>{z}</option>)}</select></Field>
          </div>
          <Field id="brief" label="What to prepare"><textarea id="brief" rows={4} required minLength={10} className="field" value={prefs.briefing.request} onChange={(e) => brief({ request: e.target.value })} /></Field>
          <p className="text-sm text-soft">{!schedule.installed ? `The automation is not installed. ${schedule.detail ?? ""}` : schedule.enabled ? `Fly.io automation is on. Next run: ${when(schedule.next_run_at)}. Last run: ${when(schedule.last_triggered_at)}.` : "Fly.io automation is paused."}</p>
        </div>
      </Section>
      <Section title="Spoken version">
        <div className="panel p-5 sm:p-6">
          <Field id="audio" label="Read reports aloud" hint="Makes an MP3 you can play here. Deepgram charges your Deepgram account for each one.">
            <select id="audio" className="field" value={prefs.audio} onChange={(e) => { setDone(false); setPrefs({ ...prefs, audio: e.target.value as Preferences["audio"] }); }}>
              <option value="off">Off</option><option value="briefing">Only the morning briefing</option><option value="all">Every job with research</option>
            </select></Field>
        </div>
      </Section>
      {error && <Problem>{error}</Problem>}
      </fieldset>
      {!locked && <div className="mt-6 flex items-center gap-4"><button className="btn btn-main" disabled={busy}>{busy ? "Saving" : "Save settings"}</button>{done && <span role="status">Saved.</span>}</div>}
    </form>
  );
}

export default function Settings() {
  const { data, error } = useData<Preferences & { schedule: Schedule }>("/settings");
  const connectors = useData<{ checked_at: string | null; connectors: Health[] }>("/connectors");
  const session = useData<Session>("/session");
  const locked = !!session.data && !session.data.can_edit && !session.data.needs_password;
  const [version, setVersion] = useState(0);
  const check = useAction();
  useEffect(() => { if (data) setVersion((v) => v || 1); }, [data]);
  return (
    <Page title="Settings" lead={locked ? "You can look at how this STAFF is set up. Only the owner can change it." : undefined}>
      <Section title="Connected services" action={!locked && <button className="btn min-h-9 px-3 text-sm" disabled={check.busy} onClick={() => check.run(async () => { await api("/connectors/check", "POST"); connectors.reload(); })}>{check.busy ? "Checking" : "Check now"}</button>}>
        {check.error && <Problem>{check.error}</Problem>}
        {!connectors.data ? <Loading error={connectors.error} /> : <>
          <ul className="panel divide-y divide-line">{connectors.data.connectors.map((c) => (
            <li key={c.name} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 px-5 py-3">
              <span className="min-w-0"><span className="font-medium">{c.label}</span>{c.optional && <span className="text-soft"> (optional)</span>}<span className="block text-sm text-soft break-words">{c.detail}</span></span><Status value={c.status} /></li>
          ))}</ul>
          <p className="mt-2 text-sm text-soft">Last checked: {when(connectors.data.checked_at)}. Accounts and keys are managed in Fly.io, never here.</p>
        </>}
      </Section>
      <div className="mt-10">{!data ? <Loading error={error} /> : version > 0 && <Form saved={{ profiles: data.profiles, active_profile: data.active_profile, audio: data.audio, briefing: data.briefing }} schedule={data.schedule} locked={locked} />}</div>
    </Page>
  );
}

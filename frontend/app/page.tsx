import Link from "next/link";
import { Icon, IconName, Stamp } from "@/components/art";
import { Badge, FIELD } from "@/components/badge";

const REPO = "https://github.com/TeevincsCrypt/Staff";

// A real job from December 26, 2026 (job_9989132865). Times are seconds after the request.
const REQUEST = "Research five interesting Solana developments from today. Identify the three most important opportunities and create two natural X posts based on the research.";
const STEPS: [IconName, string, string, string][] = [
  ["plan", "Coordinator", "Planned the job: research, then two X posts.", "1 s"],
  ["search", "Researcher", "Came back with five findings, each with a source and a quote checked against it.", "8 s"],
  ["pen", "Editor", "Wrote two posts. The fact-check sent both back, so they were rewritten.", "18 s"],
  ["search", "Researcher", "Checked the new versions and marked one phrase for a human to look at.", "20 s"],
  ["approvals", "You", "Read it, then approved it. Until that moment nothing had left.", "Your call"],
  ["box", "Delivered", "Two files saved to Box. Six memories saved to Pinecone.", "7 s later"],
];
const TEAM: [string, string, string, string[], string[]][] = [
  ["coordinator", "Coordinator", "Runs the office. Plans each job, assigns it, checks what comes back and asks for your approval.", ["Assign work to the others", "Save to Box and Pinecone, once you approve"], ["Search the web"]],
  ["researcher", "Researcher", "Reads the live web. A finding with a figure its source does not contain is thrown out.", ["Search the web with Tavily", "Fact-check the Editor"], ["Save or send anything"]],
  ["editor", "Editor", "Writes posts, threads and briefs in the style you set, using only what was found.", ["Write from the findings"], ["Search the web", "Contact the Researcher", "Save or send anything"]],
  ["presenter", "Presenter", "Reads the finished report aloud, so you can listen before you approve. Works from the Coordinator’s desk.", ["Record a report with Deepgram"], ["Edit the report", "Save or send anything"]],
];
const SPRITES = [
  ["One checkpoint, three desks", "The office is set up once and saved as a golden checkpoint. The Researcher and the Editor are forks of it."],
  ["Private lines only", "The Coordinator can call the other two. They cannot call each other, and none of them can reach the open internet."],
  ["No keys in the building", "Groq, Tavily, Pinecone, Box and Deepgram are reached through the Fly.io connector gateway. No agent ever holds an API key."],
  ["In before you are", "An automation starts the morning briefing at 8:00, or whenever you choose. With nothing to do, the Sprites sleep."],
];

export default function Landing() {
  return (
    <div className="overflow-x-clip">
      <header className="relative z-10 mx-auto flex max-w-[86rem] items-center gap-10 px-4 py-4 sm:px-8">
        <Link href="/" className="text-[30px] leading-none font-medium tracking-[-0.05em]">STAFF</Link>
        <nav aria-label="Page" className="hidden gap-6 md:flex">
          <a className="hover:underline" href="#job">A real job</a><a className="hover:underline" href="#team">The team</a><a className="hover:underline" href="#approval">Your approval</a><a className="hover:underline" href={REPO}>Code</a>
        </nav>
        <Link href="/today/" className="btn btn-main ml-auto">Open your desk <Icon name="out" /></Link>
      </header>

      <main>
        <section className="mx-auto max-w-[86rem] px-4 sm:px-8">
          <div className="relative grid gap-10 bg-sand lg:grid-cols-[minmax(0,1fr)_minmax(0,1.12fr)]">
            <div className="flex flex-col p-6 pt-10 sm:p-10 lg:py-16 lg:pr-0">
              <h1 className="text-[52px] leading-[0.98] tracking-[-0.045em] sm:text-7xl xl:text-[84px]">Your personal AI department</h1>
              <p className="mt-6 max-w-[34rem] text-lg leading-relaxed sm:text-xl">Ask once. A Coordinator, a Researcher, an Editor and a Presenter do the work, and nothing leaves the office until you say yes.</p>
              <div className="mt-8 flex flex-wrap gap-3 lg:mt-auto lg:pt-10"><Link href="/today/" className="btn btn-main min-h-12 px-5 text-base">Give them a job <Icon name="out" /></Link><a href="#job" className="btn min-h-12 bg-transparent px-5 text-base">See a real job</a></div>
            </div>
            <div className="relative grid grid-cols-4 gap-1.5 px-2 max-lg:overflow-hidden sm:gap-3 sm:px-8 lg:px-0 lg:pr-8" aria-hidden>
              {TEAM.map(([id, name], i) => (
                <div key={id} className="sway relative" style={{ animationDelay: `${-i * 1.7}s`, marginTop: ["3rem", "6.5rem", "4rem", "7rem"][i], marginBottom: ["6rem", "2.5rem", "5rem", "2rem"][i] }}>
                  <svg viewBox="0 0 100 300" preserveAspectRatio="none" className="absolute bottom-full left-0 -mb-4 h-72 w-full overflow-visible"><path d={["M10 0C30 160 44 220 50 300M95 0C70 150 56 230 50 300", "M22 0C34 150 46 230 50 300M84 0C72 150 54 230 50 300", "M4 0C30 150 46 220 50 300M88 0C74 150 56 220 50 300", "M16 0C32 150 46 230 50 300M92 0C72 150 56 230 50 300"][i]} fill="none" stroke="#febd17" strokeWidth="3" vectorEffect="non-scaling-stroke" /></svg>
                  <div className="aspect-[3/4.700]"><Badge who={id} name={name} /></div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="job" className="mx-auto grid max-w-[86rem] scroll-mt-4 gap-x-16 gap-y-12 px-4 py-20 sm:px-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:py-28">
          <div>
            <h2 className="text-4xl leading-[1.05] sm:text-5xl">Twenty seconds of work, on the record</h2>
            <p className="mt-4 max-w-[36rem] text-lg text-soft">A real job from December 26, 2026, with its real timings.</p>
            <blockquote className="mt-8 bg-sand p-6 text-xl leading-snug sm:text-2xl">{REQUEST}</blockquote>
            <div className="mt-3 bg-plum p-6 text-milk">
              <p>One of the two posts it wrote</p>
              <p className="mt-4 text-xl leading-snug sm:text-2xl">The Dec 24 Solana changelog lists Agave v5.0.0-beta.0 and three new Rust SDK crates. Jito also released v4.5.2-jito mainnet client on Dec 23.</p>
            </div>
          </div>
          <ol className="self-end">
            {STEPS.map(([icon, who, what, at], i) => (
              <li key={i} className="relative grid grid-cols-[3rem_minmax(0,1fr)_auto] gap-x-5 pb-8 last:pb-0">
                {i < STEPS.length - 1 && <span aria-hidden className="absolute top-12 left-[23px] h-[calc(100%-3rem)] w-0.5 bg-sun" />}
                <span className={`grid size-12 place-items-center border border-night ${icon === "approvals" ? "bg-sun text-night" : i < 4 ? "bg-sand" : "bg-night text-milk"}`}><Icon name={icon} className="size-6" /></span>
                <div><h3 className="text-xl">{who}</h3><p className="mt-1 text-soft">{what}</p></div>
                <span className="pt-0.5 tabular-nums">{at}</span>
              </li>
            ))}
          </ol>
        </section>

        <section id="team" className="scroll-mt-4 border-t border-line">
          <h2 className="mx-auto max-w-[86rem] px-4 pt-20 pb-10 text-4xl leading-[1.05] sm:px-8 sm:text-5xl lg:pt-28">Each one can do its own job, and nothing else</h2>
          <div className="grid sm:grid-cols-2 xl:grid-cols-4">
            {TEAM.map(([id, name, about, can, cannot]) => (
              <article key={id} className={`flex flex-col p-6 sm:p-8 2xl:p-10 ${FIELD[id]} ${id === "coordinator" ? "border-t border-night/15" : ""}`}>
                <h3 className="text-3xl">{name}</h3><p className="mt-3 text-lg leading-snug">{about}</p>
                <dl className="mt-8 mb-2"><dt className="font-medium">Can</dt>{can.map((x) => <dd key={x} className="mt-1">{x}</dd>)}<dt className="mt-5 font-medium">Cannot</dt>{cannot.map((x) => <dd key={x} className="mt-1">{x}</dd>)}</dl>
              </article>
            ))}
          </div>
        </section>

        <section id="approval" className="scroll-mt-4 bg-night text-milk">
          <div className="mx-auto grid max-w-[86rem] items-center gap-10 px-4 py-20 sm:px-8 lg:grid-cols-2 lg:py-28">
            <div>
              <h2 className="text-5xl leading-[1] sm:text-6xl">Nothing leaves without your yes</h2>
              <p className="mt-6 max-w-[34rem] text-lg leading-relaxed">Before anything is saved outside STAFF, you see the exact files and the exact words. Approve and it goes, once. Reject and it stays.</p>
              <ul className="mt-8 max-w-[34rem] border-t border-milk/25 text-lg">
                {["Say nothing, and nothing is sent. Requests expire after 72 hours.", "If the content changes after you approve it, it is blocked.", "STAFF never posts for you. It hands you the draft."].map((x) => <li key={x} className="border-b border-milk/25 py-4">{x}</li>)}
              </ul>
            </div>
            <div className="bg-sun"><Stamp className="block w-full" /></div>
          </div>
        </section>

        <section className="mx-auto max-w-[86rem] px-4 py-20 sm:px-8 lg:py-28">
          <h2 className="max-w-[18ch] text-4xl leading-[1.05] sm:text-5xl">Three desks, three Fly.io Sprites</h2>
          <dl className="mt-12 grid gap-x-16 sm:grid-cols-2">
            {SPRITES.map(([t, d]) => <div key={t} className="border-t border-line py-7"><dt className="text-2xl tracking-tight">{t}</dt><dd className="mt-2 max-w-[34rem] text-lg text-soft">{d}</dd></div>)}
          </dl>
        </section>
      </main>

      <footer className="bg-sun text-night">
        <div className="mx-auto flex max-w-[86rem] flex-wrap items-end justify-between gap-8 px-4 py-14 sm:px-8 sm:py-20">
          <div><p className="text-5xl leading-none tracking-[-0.045em] sm:text-7xl">Ready when you are.</p>
            <p className="mt-6">Built for Fly.io Hack-mas 2026. <a className="underline underline-offset-4" href={REPO}>Read the code</a></p></div>
          <Link href="/today/" className="btn min-h-12 border-night bg-night px-5 text-base text-milk hover:border-plum hover:bg-plum">Open your desk <Icon name="out" /></Link>
        </div>
      </footer>
    </div>
  );
}

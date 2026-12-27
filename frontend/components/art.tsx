/** Original line-and-flat-colour artwork. Colours are fixed: the drawings look the same in light and dark. */
const INK = "#242424", SUN = "#febd17", PLUM = "#8460b5", RED = "#e8472e", MILK = "#fdf9ec", SAND = "#e6dfc2";
const line = { stroke: INK, strokeWidth: 2.5, strokeLinecap: "round", strokeLinejoin: "round" } as const;

function Coordinator() {
  return (
    <>
      <circle cx="100" cy="70" r="51" fill={INK} />
      <path d="M8 224C8 178 48 160 100 160s92 18 92 64Z" fill={SUN} {...line} />
      <path d="M84 122h32v34c0 20-32 20-32 0Z" fill="#8a5637" {...line} />
      <path d="M84 140c10 8 22 8 32 0v-10H84Z" fill={INK} opacity=".35" />
      <path d="M81 158l19 26 19-26 10 5-14 40-15-19-15 19-14-40Z" fill={MILK} {...line} />
      <rect x="68" y="50" width="64" height="84" rx="32" fill="#8a5637" {...line} />
      <path d="M68 84c2-22 18-28 34-27 14 0 28 6 30 27 4-34-10-46-32-46S64 52 68 84Z" fill={INK} />
      <path d="M80 80q6-5 12 0M108 80q6-5 12 0" fill="none" {...line} />
      <circle cx="87" cy="90" r="3" fill={INK} /><circle cx="114" cy="90" r="3" fill={INK} />
      <path d="M101 90l-5 15h7M89 115q11 9 23 0" fill="none" {...line} />
      <path d="M58 86C54 26 146 26 142 86" fill="none" stroke={RED} strokeWidth="6" />
      <rect x="51" y="80" width="17" height="29" rx="8" fill={RED} {...line} /><rect x="132" y="80" width="17" height="29" rx="8" fill={RED} {...line} />
      <path d="M59 109c1 18 10 22 24 21" fill="none" {...line} strokeWidth="3.5" /><circle cx="86" cy="130" r="4.5" fill={INK} />
      <path d="M44 224v-26M156 224v-26" {...line} />
    </>
  );
}

function Researcher() {
  return (
    <>
      <path d="M57 78C52 36 78 20 104 22c32 2 46 26 42 62l6 58c-14 8-30 6-36 0H82c-10 7-24 7-34-1Z" fill={RED} {...line} />
      <path d="M8 224c0-44 38-62 90-62s94 18 94 62Z" fill={PLUM} {...line} />
      <path d="M84 122h32v34c0 20-32 20-32 0Z" fill="#f3c6a5" {...line} />
      <path d="M84 142c10 8 22 8 32 0v-12H84Z" fill={INK} opacity=".25" />
      <path d="M76 160c10 18 38 18 48 0l8 5c-12 28-52 28-64 0Z" fill={MILK} {...line} />
      <rect x="68" y="46" width="64" height="88" rx="32" fill="#f3c6a5" {...line} />
      <path d="M66 82c0-32 16-40 38-40 18 0 30 12 30 34-22 2-40-6-46-18-4 12-12 20-22 24Z" fill={RED} {...line} />
      <path d="M100 92l-5 14h7M88 119q8 5 18 1" fill="none" {...line} />
      <circle cx="84" cy="90" r="12" fill={MILK} fillOpacity=".6" {...line} /><circle cx="85" cy="91" r="3.2" fill={INK} />
      <path d="M145 116l26 40" stroke={INK} strokeWidth="11" strokeLinecap="round" />
      <circle cx="126" cy="88" r="31" fill={MILK} stroke={INK} strokeWidth="6" />
      <path d="M103 90c12-19 34-19 46 0-12 16-34 16-46 0Z" fill="#fff" {...line} />
      <circle cx="126" cy="89" r="10" fill={PLUM} {...line} /><circle cx="126" cy="89" r="4" fill={INK} />
      <path d="M108 72q18-12 36 0" fill="none" {...line} />
      <path d="M150 224c0-22 4-36 10-50l26 6c6 14 6 30 4 44Z" fill={PLUM} {...line} />
      <path d="M155 172c-4-16 2-26 12-28 12-2 22 6 22 18 0 8-2 14-4 18Z" fill="#f3c6a5" {...line} />
      <path d="M160 156l18-7M161 164l20-7" fill="none" {...line} />
    </>
  );
}

function Editor() {
  return (
    <>
      <path d="M8 224c0-44 40-62 92-62s92 18 92 62Z" fill={MILK} {...line} />
      <path d="M22 196c40-16 116-16 156 0M14 212c44-15 128-15 172 0" fill="none" {...line} />
      <path d="M84 120h32v36c0 20-32 20-32 0Z" fill="#c98a5e" {...line} />
      <path d="M84 142c10 8 22 8 32 0v-12H84Z" fill={INK} opacity=".3" />
      <path d="M80 158q20 20 40 0l6 8q-26 24-52 0Z" fill={RED} {...line} />
      <rect x="68" y="48" width="64" height="86" rx="32" fill="#c98a5e" {...line} />
      <path d="M67 96c-6-20-2-34 6-40h54c8 6 12 20 6 40-4-6-6-14-6-22H73c0 8-2 16-6 22Z" fill={INK} />
      <path d="M50 58c-6-26 20-40 56-36 34 3 52 18 45 36-14 9-34 11-52 11-20 0-40-3-49-11Z" fill={SUN} {...line} />
      <path d="M104 22l4-10" {...line} strokeWidth="4" />
      <circle cx="87" cy="90" r="3" fill={INK} /><circle cx="114" cy="90" r="3" fill={INK} />
      <path d="M81 82h12M108 82h12M101 91l-5 14h7" fill="none" {...line} />
      <path d="M100 111c-7-4-14-2-18 5 8 3 14 2 18-2 4 4 10 5 18 2-4-7-11-9-18-5Z" fill={INK} />
      <g transform="rotate(38 156 150)">
        <rect x="147" y="78" width="19" height="104" fill={SUN} {...line} /><path d="M156.500 82v98" stroke={INK} strokeWidth="1.5" />
        <rect x="147" y="66" width="19" height="15" rx="4" fill={RED} {...line} />
        <path d="M147 182h19l-9.500 26Z" fill={SAND} {...line} /><path d="M153 199h7l-3.500 9Z" fill={INK} />
      </g>
      <path d="M134 176c-2-14 8-24 20-22 12 0 20 8 20 18 0 8-4 14-10 16l-22 2Z" fill="#c98a5e" {...line} />
      <path d="M144 160l16 9M139 168l16 9" fill="none" {...line} />
      <path d="M132 224c0-16 4-28 10-36l28-2c10 10 14 24 14 38Z" fill={MILK} {...line} /><path d="M137 204h42" {...line} />
    </>
  );
}

function Presenter() {
  return (
    <>
      <path d="M8 224c0-44 40-62 92-62s92 18 92 62Z" fill={PLUM} {...line} />
      <path d="M84 120h32v36c0 20-32 20-32 0Z" fill="#a86b43" {...line} />
      <path d="M84 142c10 8 22 8 32 0v-12H84Z" fill={INK} opacity=".3" />
      <path d="M80 158l20 24 20-24 14 7-34 59-34-59Z" fill={MILK} {...line} />
      <path d="M100 184l-20-10v20ZM100 184l20-10v20Z" fill={SUN} {...line} /><circle cx="100" cy="184" r="4.5" fill={SUN} {...line} />
      <rect x="68" y="48" width="64" height="86" rx="32" fill="#a86b43" {...line} />
      <path d="M66 92c-14-12-14-34 0-42 2-20 26-32 44-24 20-4 36 12 32 30 10 10 4 28-8 36 0-12-4-20-10-26-16 4-34 2-46-4-8 8-12 16-12 30Z" fill={MILK} {...line} />
      <circle cx="85" cy="91" r="11" fill={MILK} fillOpacity=".35" {...line} /><circle cx="115" cy="91" r="11" fill={MILK} fillOpacity=".35" {...line} /><path d="M96 90q4-3 8 0" fill="none" {...line} />
      <circle cx="86" cy="91" r="3" fill={INK} /><circle cx="114" cy="91" r="3" fill={INK} />
      <path d="M100 95l-4 11h6" fill="none" {...line} />
      <path d="M89 113q11 3 22 0c0 14-22 14-22 0Z" fill={INK} {...line} /><path d="M94 121q6-4 12 0-6 4-12 0Z" fill={RED} />
      <path d="M158 224v-44" stroke={INK} strokeWidth="7" />
      <path d="M134 138c0 48 48 48 48 0" fill="none" stroke={INK} strokeWidth="5" strokeLinecap="round" />
      <rect x="141" y="94" width="34" height="66" rx="17" fill={SUN} {...line} /><path d="M141 130h34v13c0 23-34 23-34 0Z" fill={INK} {...line} />
      <path d="M148 107h20M145 118h26" {...line} />
    </>
  );
}

const PEOPLE = { coordinator: Coordinator, researcher: Researcher, editor: Editor, presenter: Presenter } as const;
export type Person = keyof typeof PEOPLE;

export function Portrait({ who, className = "" }: { who: string; className?: string }) {
  const Art = PEOPLE[who as Person] ?? Coordinator;
  return <svg viewBox="0 0 200 222" aria-hidden className={className}><Art /></svg>;
}

/** A hand holding an approval stamp above the paper it is about to mark. */
export function Stamp({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 420 340" aria-hidden className={className}>
      <g transform="rotate(-7 170 250)">
        <rect x="26" y="176" width="290" height="190" fill={MILK} {...line} />
        <path d="M52 206h120M52 226h150M52 246h96" {...line} strokeWidth="5" opacity=".85" />
        <rect x="52" y="276" width="124" height="42" fill="none" stroke={PLUM} strokeWidth="5" />
        <path d="M70 298l12 11 22-23M116 298h42" fill="none" stroke={PLUM} strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" />
      </g>
      <ellipse cx="262" cy="292" rx="84" ry="10" fill={INK} opacity=".22" />
      <path d="M190 236h144v26H190Z" fill={INK} {...line} /><path d="M198 262h128v12H198Z" fill={PLUM} {...line} />
      <path d="M212 236c0-26 30-20 34-52h32c4 32 34 26 34 52Z" fill={RED} {...line} />
      <path d="M238 184c-16-16-18-56 24-56s40 40 24 56Z" fill={RED} {...line} />
      <path d="M424 40L330 92c-22-2-46 0-66 10-22 10-42 24-44 36-1 10 10 12 18 6l24-14c-8 14-20 24-24 38-2 10 8 14 15 8 10-8 14-18 24-26-4 12-10 22-10 32 1 10 12 11 17 3 6-10 8-20 16-28 0 10-3 18-1 25 3 9 13 7 15-2 4-16 10-28 26-38l84-28Z" fill="#c98a5e" {...line} />
      <path d="M430 24l-86 52 26 52 60-14Z" fill={MILK} {...line} /><path d="M430 6l-62 48 30 66 32-6Z" fill={PLUM} {...line} />
    </svg>
  );
}

const ICONS = {
  today: "M3 9l7-6 7 6v8h-5v-5H8v5H3Z", jobs: "M3 6h14v11H3ZM7 6V3h6v3M3 11h14", approvals: "M4 17h12M5 14h10v-2.500h-3.500c0-3 2-3 2-5.500a3.500 3.500 0 0 0-7 0c0 2.500 2 2.500 2 5.500H5Z",
  files: "M3 4h5l2 2.500h7V16H3Z", team: "M7 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM1.500 17c0-7 11-7 11 0M13 3.500a3 3 0 0 1 0 5.300M14.500 11.500c2.500.5 4 2.500 4 5.500",
  settings: "M3 6h8M15 6h2M3 14h2M9 14h8M13 4v4M7 12v4", out: "M6 14L14 6M7 6h7v7", plan: "M4 3h12v14H4ZM7 7h6M7 10h6M7 13h3", search: "M9 15A6 6 0 1 0 9 3a6 6 0 0 0 0 12ZM13.500 13.500L18 18",
  voice: "M10 12a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v4a3 3 0 0 0 3 3ZM4 9c0 8 12 8 12 0M10 15v3",
  pen: "M3 17l1-4L14 3l3 3L7 16Z", you: "M10 9a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7ZM3 18c0-9 14-9 14 0", box: "M3 6.500L10 3l7 3.500v7L10 17l-7-3.500ZM3 6.500L10 10l7-3.500M10 10v7", clock: "M10 18a8 8 0 1 0 0-16 8 8 0 0 0 0 16ZM10 5.500V10l3 2",
  arrow: "M4 10h12M11 5l5 5-5 5",
};
export type IconName = keyof typeof ICONS;
export const Icon = ({ name, className = "size-5" }: { name: IconName; className?: string }) => (
  <svg viewBox="0 0 20 20" aria-hidden className={`shrink-0 ${className}`} fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><path d={ICONS[name]} /></svg>
);

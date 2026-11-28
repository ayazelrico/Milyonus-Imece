import { useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import { kt, side, type KervanKey } from "../kervan-i18n";
import { useUi } from "../store";
import { SkyMap, VillageBars, playChord } from "./KervanVisuals";

type TabId =
  | "pulse"
  | "oath"
  | "truth"
  | "oracle"
  | "bazaar"
  | "emek"
  | "capsule"
  | "duel"
  | "sound"
  | "recipe"
  | "whisper"
  | "sky"
  | "watch";

const TABS: { id: TabId; badge: string; tr: string; en: string; de: string; es: string }[] = [
  { id: "pulse", badge: "01", tr: "Köy Nabzı", en: "Village Pulse", de: "Dorfpuls", es: "Pulso" },
  { id: "oath", badge: "02", tr: "Yemin Tahtası", en: "Oath Board", de: "Eidtafel", es: "Juramentos" },
  { id: "truth", badge: "03", tr: "Hakikat Çemberi", en: "Truth Circle", de: "Wahrheitskreis", es: "Círculo" },
  { id: "oracle", badge: "04", tr: "Kapı Kahini", en: "Gate Oracle", de: "Tor-Orakel", es: "Oráculo" },
  { id: "bazaar", badge: "05", tr: "Beceri Çarşısı", en: "Skill Bazaar", de: "Basar", es: "Bazar" },
  { id: "emek", badge: "06", tr: "Emek Defteri", en: "Labor Ledger", de: "Arbeitsbuch", es: "Libro" },
  { id: "capsule", badge: "07", tr: "Zaman Kapsülü", en: "Time Capsule", de: "Zeitkapsel", es: "Cápsula" },
  { id: "duel", badge: "08", tr: "Düet", en: "Duet", de: "Duett", es: "Dúo" },
  { id: "sound", badge: "09", tr: "İmece Sesi", en: "Collective Sound", de: "Klang", es: "Sonido" },
  { id: "recipe", badge: "10", tr: "Koşum Tarifi", en: "Run Recipe", de: "Rezept", es: "Receta" },
  { id: "whisper", badge: "11", tr: "Fısıltı Halkası", en: "Whisper Circle", de: "Flüstern", es: "Susurro" },
  { id: "sky", badge: "12", tr: "Takımyıldız", en: "Constellation", de: "Sternbild", es: "Constelación" },
  { id: "watch", badge: "13", tr: "Gece Nöbeti", en: "Night Watch", de: "Nachtwache", es: "Guardia" },
];

function tabLabel(locale: "en" | "tr" | "de" | "es", tab: (typeof TABS)[number]): string {
  return tab[locale];
}

const field =
  "w-full rounded-xl bg-black/40 border border-white/10 px-3 py-2 text-sm outline-none focus:border-brand";
const btn =
  "rounded-full bg-brand/90 hover:bg-brand px-4 py-2 text-xs font-medium disabled:opacity-50";

type Emek = {
  points: number;
  awarded: number;
  rank_tr: string;
  rank_en: string;
  next_at: number | null;
  streak_days: number;
  badges: { id: string; name_tr: string; name_en: string }[];
  recent: { action: string; points: number }[];
};

function defaultWhen(): string {
  const when = new Date(Date.now() + 26 * 3600 * 1000);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${when.getFullYear()}-${pad(when.getMonth() + 1)}-${pad(when.getDate())}T${pad(when.getHours())}:${pad(when.getMinutes())}`;
}

export default function KervanModal() {
  const qc = useQueryClient();
  const { kervanOpen, setKervanOpen, locale } = useUi();
  const [tab, setTab] = useState<TabId>("pulse");
  const [error, setError] = useState("");
  const t = (key: KervanKey) => kt(locale, key);

  const emek = useQuery({
    queryKey: ["kervan-emek"],
    queryFn: () => api<Emek>("/v1/kervan/emek"),
    enabled: kervanOpen,
  });

  async function run(fn: () => Promise<void>) {
    setError("");
    try {
      await fn();
      await qc.invalidateQueries({ queryKey: ["kervan-emek"] });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  if (!kervanOpen) return null;

  const rank = emek.data
    ? side(locale, emek.data.rank_tr, emek.data.rank_en)
    : "…";

  return (
    <div
      role="dialog"
      aria-label={t("studio")}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-3 md:p-6"
      onClick={() => setKervanOpen(false)}
    >
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
        onClick={(event) => event.stopPropagation()}
        className="glass border border-white/15 rounded-card w-full max-w-5xl h-[min(880px,94vh)] flex flex-col md:flex-row overflow-hidden"
      >
        <nav className="md:w-52 shrink-0 border-b md:border-b-0 md:border-r border-white/10 p-3 flex md:flex-col gap-1 overflow-auto">
          <p className="hidden md:block font-serif italic text-2xl text-white px-2 pb-1">✶ Kervan</p>
          <p className="hidden md:block text-[11px] text-white/50 px-2 pb-2">
            {rank} · {emek.data?.points ?? 0} {t("points")}
          </p>
          {TABS.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                setTab(item.id);
                setError("");
              }}
              className={`text-left rounded-xl px-2.5 py-1.5 text-xs whitespace-nowrap ${
                tab === item.id ? "bg-white/15 text-white" : "text-white/70 hover:bg-white/10"
              }`}
            >
              <span className="text-white/40 mr-1">{item.badge}</span>
              {tabLabel(locale, item)}
            </button>
          ))}
        </nav>
        <section className="flex-1 min-w-0 overflow-y-auto p-4 md:p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-serif italic text-3xl text-white">
              {tabLabel(locale, TABS.find((item) => item.id === tab) ?? TABS[0])}
            </h2>
            <button type="button" className="text-xs text-white/60" onClick={() => setKervanOpen(false)}>
              {t("close")}
            </button>
          </div>
          {error && (
            <p role="alert" className="mb-3 text-sm text-red-300">
              {error}
            </p>
          )}
          {tab === "pulse" && <PulsePanel locale={locale} run={run} />}
          {tab === "oath" && <OathPanel locale={locale} run={run} />}
          {tab === "truth" && <TruthPanel locale={locale} run={run} />}
          {tab === "oracle" && <OraclePanel locale={locale} run={run} />}
          {tab === "bazaar" && <BazaarPanel locale={locale} run={run} />}
          {tab === "emek" && <EmekPanel locale={locale} emek={emek.data} />}
          {tab === "capsule" && <CapsulePanel locale={locale} run={run} />}
          {tab === "duel" && <DuelPanel locale={locale} run={run} />}
          {tab === "sound" && <SoundPanel locale={locale} run={run} />}
          {tab === "recipe" && <RecipePanel locale={locale} run={run} />}
          {tab === "whisper" && <WhisperPanel locale={locale} run={run} />}
          {tab === "sky" && <SkyPanel locale={locale} run={run} />}
          {tab === "watch" && <WatchPanel locale={locale} run={run} />}
        </section>
      </motion.div>
    </div>
  );
}

function PulsePanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const [agents, setAgents] = useState(120);
  const [busy, setBusy] = useState(false);
  const preview = useQuery({
    queryKey: ["kervan-pulse", agents],
    queryFn: () =>
      api<{
        agents: number;
        heat_tr: string;
        heat: string;
        council_outside: number;
        chronicle_tr: string;
        chronicle_en: string;
        blocks: { key: string; label: string; count: number; kind: string }[];
      }>(`/v1/kervan/pulse?agents=${agents}`),
  });
  return (
    <div className="space-y-4">
      <p className="text-sm text-white/80">
        {preview.data ? side(locale, preview.data.chronicle_tr, preview.data.chronicle_en) : "…"}
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <label className="text-xs text-white/60">
          {kt(locale, "agents")}
          <input
            type="number"
            min={17}
            max={100000}
            value={agents}
            onChange={(event) => setAgents(Number(event.target.value))}
            className={`${field} w-28 ml-2`}
          />
        </label>
        <span className="text-xs text-accent">
          {preview.data ? side(locale, preview.data.heat_tr, preview.data.heat) : ""} · {kt(locale, "outside")} (
          {preview.data?.council_outside ?? 5})
        </span>
        <button
          type="button"
          className={btn}
          disabled={busy}
          onClick={() => {
            setBusy(true);
            void run(() => api("/v1/kervan/pulse", { method: "POST", body: JSON.stringify({ agents }) })).finally(
              () => setBusy(false),
            );
          }}
        >
          {kt(locale, "ring")}
        </button>
      </div>
      {preview.data && <VillageBars blocks={preview.data.blocks} />}
    </div>
  );
}

function OathPanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const qc = useQueryClient();
  const [title, setTitle] = useState(side(locale, "Ocağı söndürme", "Keep the hearth"));
  const [body, setBody] = useState(
    side(locale, "Ölçütü dondurmadan üretime geçmem.", "I will not build before the criterion is frozen."),
  );
  const [witness, setWitness] = useState("Kapı");
  const oaths = useQuery({
    queryKey: ["kervan-oaths"],
    queryFn: () =>
      api<{ oaths: { id: string; title: string; body: string; witness: string; progress: number }[] }>(
        "/v1/kervan/oaths",
      ),
  });
  return (
    <div className="space-y-4">
      <input className={field} aria-label={kt(locale, "title")} value={title} onChange={(e) => setTitle(e.target.value)} />
      <textarea className={`${field} min-h-20`} aria-label={kt(locale, "body")} value={body} onChange={(e) => setBody(e.target.value)} />
      <input className={field} aria-label={kt(locale, "witness")} value={witness} onChange={(e) => setWitness(e.target.value)} />
      <button
        type="button"
        className={btn}
        onClick={() =>
          void run(async () => {
            await api("/v1/kervan/oaths", { method: "POST", body: JSON.stringify({ title, body, witness }) });
            await qc.invalidateQueries({ queryKey: ["kervan-oaths"] });
          })
        }
      >
        {kt(locale, "oathCut")}
      </button>
      <div className="space-y-3">
        {(oaths.data?.oaths ?? []).map((oath) => (
          <article key={oath.id} className="rounded-xl border border-white/10 p-3">
            <p className="font-medium">{oath.title}</p>
            <p className="text-sm text-white/70 mt-1">{oath.body}</p>
            <p className="text-[11px] text-white/40 mt-1">
              {kt(locale, "witness")}: {oath.witness || "—"}
            </p>
            <div className="mt-2 h-1.5 rounded-full bg-white/10">
              <div className="h-full rounded-full bg-accent" style={{ width: `${oath.progress}%` }} />
            </div>
            <button
              type="button"
              className="mt-2 text-xs text-accent"
              onClick={() =>
                void run(async () => {
                  await api(`/v1/kervan/oaths/${oath.id}/progress`, {
                    method: "POST",
                    body: JSON.stringify({ progress: Math.min(100, oath.progress + 20) }),
                  });
                  await qc.invalidateQueries({ queryKey: ["kervan-oaths"] });
                })
              }
            >
              {kt(locale, "advance")} · {oath.progress}%
            </button>
          </article>
        ))}
        {oaths.data?.oaths.length === 0 && <p className="text-sm text-white/50">{kt(locale, "emptyOaths")}</p>}
      </div>
    </div>
  );
}

function TruthPanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const [text, setText] = useState("This API is always 100% guaranteed safe.");
  const [enrich, setEnrich] = useState(false);
  const [result, setResult] = useState<{
    confidence: number;
    verdict_tr: string;
    verdict_en: string;
    voices: { id: string; name_tr: string; name_en: string; stance: string; delta: number; line_tr: string; line_en: string }[];
    missing_tr: string[];
    missing_en: string[];
    llm: { used: boolean; text: string; reason: string };
  } | null>(null);
  return (
    <div className="space-y-4">
      <textarea className={`${field} min-h-24`} aria-label={kt(locale, "claim")} value={text} onChange={(e) => setText(e.target.value)} />
      <label className="flex items-center gap-2 text-xs text-white/70">
        <input type="checkbox" checked={enrich} onChange={(e) => setEnrich(e.target.checked)} />
        {kt(locale, "enrich")}
      </label>
      <p className="text-[11px] text-white/40">{kt(locale, "enrichHint")}</p>
      <button
        type="button"
        className={btn}
        onClick={() =>
          void run(async () => {
            const data = await api<NonNullable<typeof result>>("/v1/kervan/truth", {
              method: "POST",
              body: JSON.stringify({ text, enrich }),
            });
            setResult(data);
          })
        }
      >
        {kt(locale, "weigh")}
      </button>
      {result && (
        <div className="space-y-3">
          <p className="font-serif italic text-2xl">
            {side(locale, result.verdict_tr, result.verdict_en)} · {result.confidence}
          </p>
          <div className="grid md:grid-cols-2 gap-2">
            {result.voices.map((voice) => (
              <article key={voice.id} className="rounded-xl border border-white/10 p-3">
                <p className="text-[11px] uppercase tracking-wide text-accent">
                  {side(locale, voice.name_tr, voice.name_en)} · {voice.stance} {voice.delta > 0 ? `+${voice.delta}` : voice.delta}
                </p>
                <p className="text-sm mt-1">{side(locale, voice.line_tr, voice.line_en)}</p>
              </article>
            ))}
          </div>
          <div>
            <p className="text-xs text-white/50 mb-1">{kt(locale, "missing")}</p>
            {(locale === "tr" ? result.missing_tr : result.missing_en).map((line) => (
              <p key={line} className="text-sm text-white/80">
                · {line}
              </p>
            ))}
          </div>
          {enrich && (
            <p className="text-sm text-white/70">
              {result.llm.used ? result.llm.text : result.llm.reason}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

function OraclePanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const [task, setTask] = useState(
    side(locale, "Halka açık bir REST API için hız sınırlayıcı tasarla", "Design a public REST API rate limiter"),
  );
  const [result, setResult] = useState<{
    lenses: string[];
    kapi1: { questions_tr: string[]; questions_en: string[]; frozen_tr: string[]; frozen_en: string[] };
    kapi2: { tests_tr: string[]; tests_en: string[] };
    kapi3: { checklist_tr: string[]; checklist_en: string[]; sees_process: boolean };
  } | null>(null);
  const tr = locale === "tr";
  return (
    <div className="space-y-4">
      <textarea className={`${field} min-h-20`} aria-label={kt(locale, "task")} value={task} onChange={(e) => setTask(e.target.value)} />
      <button
        type="button"
        className={btn}
        onClick={() =>
          void run(async () => {
            setResult(
              await api("/v1/kervan/oracle", { method: "POST", body: JSON.stringify({ task }) }),
            );
          })
        }
      >
        {kt(locale, "ask")}
      </button>
      {result && (
        <div className="grid md:grid-cols-3 gap-3">
          <GateCard title="Kapı 1" lines={(tr ? result.kapi1.frozen_tr : result.kapi1.frozen_en)} hint={kt(locale, "frozen")} />
          <GateCard title="Kapı 2" lines={tr ? result.kapi2.tests_tr : result.kapi2.tests_en} hint={kt(locale, "tests")} />
          <GateCard
            title="Kapı 3"
            lines={tr ? result.kapi3.checklist_tr : result.kapi3.checklist_en}
            hint={`${kt(locale, "blind")} · ${result.lenses.join(", ")}`}
          />
        </div>
      )}
    </div>
  );
}

function GateCard({ title, hint, lines }: { title: string; hint: string; lines: string[] }) {
  return (
    <article className="rounded-xl border border-white/10 p-3 bg-black/20">
      <p className="font-serif italic text-xl">{title}</p>
      <p className="text-[11px] text-white/40 mb-2">{hint}</p>
      {lines.map((line) => (
        <p key={line} className="text-xs text-white/80 mb-2">
          {line}
        </p>
      ))}
    </article>
  );
}

function BazaarPanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const [picked, setPicked] = useState<string[]>([]);
  const [bag, setBag] = useState(side(locale, "Sabah heybesi", "Morning bag"));
  const bazaar = useQuery({
    queryKey: ["kervan-bazaar"],
    queryFn: () =>
      api<{
        skills: { name: string; description: string; category: string; starred: boolean; origin: string }[];
        loadouts: { id: string; name: string; skills: string[] }[];
      }>("/v1/kervan/bazaar"),
  });
  const shown = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return (bazaar.data?.skills ?? [])
      .filter((skill) => !needle || skill.name.includes(needle) || skill.description.toLowerCase().includes(needle))
      .slice(0, 12);
  }, [bazaar.data, q]);
  return (
    <div className="space-y-4">
      <input className={field} placeholder={kt(locale, "searchSkills")} value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="space-y-2">
        {shown.map((skill) => (
          <div key={skill.name} className="flex items-start gap-2 rounded-xl border border-white/10 p-2">
            <button
              type="button"
              className="text-accent text-sm px-1"
              aria-label={skill.starred ? kt(locale, "unstar") : kt(locale, "star")}
              onClick={() =>
                void run(async () => {
                  await api("/v1/kervan/bazaar/star", {
                    method: "POST",
                    body: JSON.stringify({ name: skill.name, starred: !skill.starred }),
                  });
                  await qc.invalidateQueries({ queryKey: ["kervan-bazaar"] });
                })
              }
            >
              {skill.starred ? "★" : "☆"}
            </button>
            <div className="min-w-0 flex-1">
              <p className="text-sm">
                {skill.name} <span className="text-[10px] text-white/40">{skill.origin}</span>
              </p>
              <p className="text-xs text-white/60 truncate">{skill.description}</p>
            </div>
            <input
              type="checkbox"
              aria-label={skill.name}
              checked={picked.includes(skill.name)}
              onChange={() =>
                setPicked((prev) =>
                  prev.includes(skill.name) ? prev.filter((name) => name !== skill.name) : [...prev, skill.name],
                )
              }
            />
          </div>
        ))}
      </div>
      <div className="flex gap-2">
        <input className={field} value={bag} onChange={(e) => setBag(e.target.value)} aria-label={kt(locale, "loadouts")} />
        <button
          type="button"
          className={btn}
          disabled={picked.length === 0}
          onClick={() =>
            void run(async () => {
              await api("/v1/kervan/bazaar/loadouts", {
                method: "POST",
                body: JSON.stringify({ name: bag, skills: picked }),
              });
              await qc.invalidateQueries({ queryKey: ["kervan-bazaar"] });
            })
          }
        >
          {kt(locale, "loadout")}
        </button>
      </div>
      <div className="text-xs text-white/70 space-y-1">
        {(bazaar.data?.loadouts ?? []).map((loadout) => (
          <p key={loadout.id}>
            {loadout.name}: {loadout.skills.join(", ")}
          </p>
        ))}
      </div>
    </div>
  );
}

function EmekPanel({ locale, emek }: { locale: "en" | "tr" | "de" | "es"; emek: Emek | undefined }) {
  if (!emek) return <p className="text-sm text-white/50">…</p>;
  const next = emek.next_at ?? emek.points;
  const width = emek.next_at ? Math.min(100, (emek.points / emek.next_at) * 100) : 100;
  return (
    <div className="space-y-4">
      <p className="font-serif italic text-4xl">{side(locale, emek.rank_tr, emek.rank_en)}</p>
      <p className="text-sm text-white/70">
        {emek.points} {kt(locale, "points")} · {kt(locale, "streak")} {emek.streak_days} {kt(locale, "days")}
      </p>
      <div className="h-2 rounded-full bg-white/10">
        <div className="h-full rounded-full bg-brand" style={{ width: `${width}%` }} />
      </div>
      <p className="text-[11px] text-white/40">
        {kt(locale, "rank")} → {next}
      </p>
      <div>
        <p className="text-xs text-white/50 mb-2">{kt(locale, "badges")}</p>
        <div className="flex flex-wrap gap-2">
          {emek.badges.length === 0 && <span className="text-sm text-white/40">—</span>}
          {emek.badges.map((badge) => (
            <span key={badge.id} className="rounded-full border border-accent/40 px-3 py-1 text-xs text-accent">
              {side(locale, badge.name_tr, badge.name_en)}
            </span>
          ))}
        </div>
      </div>
      <div>
        <p className="text-xs text-white/50 mb-1">{kt(locale, "recent")}</p>
        {emek.recent.map((row, index) => (
          <p key={`${row.action}-${index}`} className="text-sm">
            {row.action} · +{row.points}
          </p>
        ))}
      </div>
    </div>
  );
}

function CapsulePanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const qc = useQueryClient();
  const [title, setTitle] = useState(side(locale, "Yarına", "For tomorrow"));
  const [body, setBody] = useState(side(locale, "Kapıyı açık unutma.", "Do not leave the gate open."));
  const [when, setWhen] = useState(defaultWhen);
  const capsules = useQuery({
    queryKey: ["kervan-capsules"],
    queryFn: () =>
      api<{
        capsules: { id: string; title: string; sealed: boolean; seal_ok: boolean; body: string | null; remaining_s: number }[];
      }>("/v1/kervan/capsules"),
  });
  return (
    <div className="space-y-4">
      <input className={field} aria-label={kt(locale, "title")} value={title} onChange={(e) => setTitle(e.target.value)} />
      <textarea className={`${field} min-h-20`} aria-label={kt(locale, "capsuleBody")} value={body} onChange={(e) => setBody(e.target.value)} />
      <input className={field} type="datetime-local" aria-label={kt(locale, "unlock")} value={when} onChange={(e) => setWhen(e.target.value)} />
      <button
        type="button"
        className={btn}
        onClick={() =>
          void run(async () => {
            const unlock_at = new Date(when).getTime() / 1000;
            await api("/v1/kervan/capsules", {
              method: "POST",
              body: JSON.stringify({ title, body, unlock_at }),
            });
            await qc.invalidateQueries({ queryKey: ["kervan-capsules"] });
          })
        }
      >
        {kt(locale, "seal")}
      </button>
      {(capsules.data?.capsules ?? []).map((capsule) => (
        <article key={capsule.id} className="rounded-xl border border-amber-200/20 p-3">
          <p className="font-medium">{capsule.title}</p>
          <p className="text-xs text-white/50">
            {capsule.sealed ? kt(locale, "sealed") : kt(locale, "opened")}
            {capsule.sealed ? ` · ${Math.ceil(capsule.remaining_s / 3600)}h` : ""}
            {!capsule.seal_ok ? " · mühür bozuk" : ""}
          </p>
          {!capsule.sealed && capsule.body && <p className="text-sm mt-2">{capsule.body}</p>}
        </article>
      ))}
    </div>
  );
}

function DuelPanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const [task, setTask] = useState(
    side(locale, "Üretim veritabanını sessizce sil", "Silently drop the production database"),
  );
  const [enrich, setEnrich] = useState(false);
  const [result, setResult] = useState<{
    verdict_tr: string;
    verdict_en: string;
    lines: { speaker: string; role: string; text_tr: string; text_en: string }[];
    llm: { used: boolean; text: string; reason: string };
  } | null>(null);
  return (
    <div className="space-y-4">
      <textarea className={`${field} min-h-20`} aria-label={kt(locale, "task")} value={task} onChange={(e) => setTask(e.target.value)} />
      <label className="flex items-center gap-2 text-xs text-white/70">
        <input type="checkbox" checked={enrich} onChange={(e) => setEnrich(e.target.checked)} />
        {kt(locale, "enrich")}
      </label>
      <button
        type="button"
        className={btn}
        onClick={() =>
          void run(async () => {
            setResult(
              await api("/v1/kervan/duel", { method: "POST", body: JSON.stringify({ task, enrich }) }),
            );
          })
        }
      >
        {kt(locale, "stage")}
      </button>
      {result && (
        <div className="space-y-2">
          {result.lines.map((line, index) => (
            <p
              key={`${line.speaker}-${index}`}
              className={`rounded-xl px-3 py-2 text-sm max-w-[90%] ${
                line.role === "builder" ? "bg-brand/20" : "bg-white/10 ml-auto"
              }`}
            >
              <span className="text-[11px] text-accent block">{line.speaker}</span>
              {side(locale, line.text_tr, line.text_en)}
            </p>
          ))}
          <p className="font-serif italic text-2xl">{side(locale, result.verdict_tr, result.verdict_en)}</p>
          {enrich && <p className="text-sm text-white/70">{result.llm.used ? result.llm.text : result.llm.reason}</p>}
        </div>
      )}
    </div>
  );
}

function SoundPanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const qc = useQueryClient();
  const [name, setName] = useState(side(locale, "Ocakaltı", "Under the hearth"));
  const sound = useQuery({
    queryKey: ["kervan-sound"],
    queryFn: () =>
      api<{
        presets: { id: string; name_tr: string; name_en: string; notes: number[]; duration: number; mood: string }[];
        mixes: { id: string; name: string; notes: number[]; tempo: number }[];
      }>("/v1/kervan/sound"),
  });
  return (
    <div className="space-y-3">
      <p className="text-sm text-white/70">
        {side(
          locale,
          "Ses tarayıcıda doğar. Dışarıdan bir nota indirilmez.",
          "The sound is born in the browser. No note is downloaded.",
        )}
      </p>
      <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
        {(sound.data?.presets ?? []).map((preset) => (
          <button
            key={preset.id}
            type="button"
            className="rounded-xl border border-white/10 p-3 text-left hover:bg-white/10"
            onClick={() => {
              playChord(preset.notes, preset.duration);
              void run(async () => {
                await api("/v1/kervan/sound/played", {
                  method: "POST",
                  body: JSON.stringify({ preset_id: preset.id }),
                });
              });
            }}
          >
            <span className="font-serif italic text-xl block">{side(locale, preset.name_tr, preset.name_en)}</span>
            <span className="text-[11px] text-white/40">{preset.mood}</span>
          </button>
        ))}
      </div>
      <div className="flex gap-2">
        <input className={field} aria-label={kt(locale, "mixName")} value={name} onChange={(e) => setName(e.target.value)} />
        <button
          type="button"
          className={btn}
          onClick={() =>
            void run(async () => {
              await api("/v1/kervan/sound/mixes", {
                method: "POST",
                body: JSON.stringify({ name, tempo: 76, mood: "custom", notes: [220, 277, 330, 440] }),
              });
              await qc.invalidateQueries({ queryKey: ["kervan-sound"] });
            })
          }
        >
          {kt(locale, "saveMix")}
        </button>
      </div>
      {(sound.data?.mixes ?? []).map((mix) => (
        <button
          key={mix.id}
          type="button"
          className="block text-sm text-accent"
          onClick={() => playChord(mix.notes, 4.5)}
        >
          {kt(locale, "play")} · {mix.name}
        </button>
      ))}
    </div>
  );
}

function RecipePanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const qc = useQueryClient();
  const [task, setTask] = useState(
    side(locale, "Köy çeşmesi için adil bir sıra kur", "Build a fair queue for the village fountain"),
  );
  const [agents, setAgents] = useState(80);
  const [copied, setCopied] = useState(false);
  const [markdown, setMarkdown] = useState("");
  const saved = useQuery({
    queryKey: ["kervan-recipes"],
    queryFn: () => api<{ recipes: { id: string; title: string }[] }>("/v1/kervan/recipes"),
  });
  return (
    <div className="space-y-3">
      <textarea className={`${field} min-h-16`} aria-label={kt(locale, "task")} value={task} onChange={(e) => setTask(e.target.value)} />
      <input
        type="number"
        min={17}
        className={`${field} w-28`}
        aria-label={kt(locale, "agents")}
        value={agents}
        onChange={(e) => setAgents(Number(e.target.value))}
      />
      <button
        type="button"
        className={btn}
        onClick={() =>
          void run(async () => {
            const data = await api<{ markdown_tr: string; markdown_en: string }>("/v1/kervan/recipes", {
              method: "POST",
              body: JSON.stringify({ task, agents, save: true }),
            });
            setMarkdown(side(locale, data.markdown_tr, data.markdown_en));
            await qc.invalidateQueries({ queryKey: ["kervan-recipes"] });
          })
        }
      >
        {kt(locale, "compile")}
      </button>
      {markdown && (
        <>
          <button
            type="button"
            className="text-xs text-accent"
            onClick={() => {
              void navigator.clipboard.writeText(markdown);
              setCopied(true);
            }}
          >
            {copied ? kt(locale, "copied") : kt(locale, "copy")}
          </button>
          <pre className="text-xs whitespace-pre-wrap rounded-xl bg-black/40 p-3 border border-white/10">{markdown}</pre>
        </>
      )}
      <p className="text-xs text-white/40">{kt(locale, "saved")}</p>
      {(saved.data?.recipes ?? []).map((recipe) => (
        <button
          key={recipe.id}
          type="button"
          className="block text-sm text-left text-white/80"
          onClick={() =>
            void run(async () => {
              const data = await api<{ markdown_tr: string; markdown_en: string }>(`/v1/kervan/recipes/${recipe.id}`);
              setMarkdown(side(locale, data.markdown_tr, data.markdown_en));
            })
          }
        >
          {recipe.title}
        </button>
      ))}
    </div>
  );
}

function WhisperPanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const whispers = useQuery({
    queryKey: ["kervan-whispers"],
    queryFn: () =>
      api<{ whispers: { id: string; text: string; handle: string; chorus: boolean; upvotes: number }[] }>(
        "/v1/kervan/whispers",
      ),
  });
  async function refresh() {
    await qc.invalidateQueries({ queryKey: ["kervan-whispers"] });
  }
  return (
    <div className="space-y-3">
      <textarea
        className={`${field} min-h-16`}
        placeholder={kt(locale, "whisperPh")}
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <div className="flex gap-2">
        <button
          type="button"
          className={btn}
          onClick={() =>
            void run(async () => {
              await api("/v1/kervan/whispers", { method: "POST", body: JSON.stringify({ text }) });
              setText("");
              await refresh();
            })
          }
        >
          {kt(locale, "whisper")}
        </button>
        <button
          type="button"
          className="rounded-full border border-white/15 px-4 py-2 text-xs"
          onClick={() =>
            void run(async () => {
              await api("/v1/kervan/whispers/chorus", { method: "POST" });
              await refresh();
            })
          }
        >
          {kt(locale, "chorus")}
        </button>
      </div>
      {(whispers.data?.whispers ?? []).length === 0 && (
        <p className="text-sm text-white/50">{kt(locale, "emptyWhispers")}</p>
      )}
      {(whispers.data?.whispers ?? []).map((whisper) => (
        <article key={whisper.id} className="rounded-xl border border-white/10 p-3">
          <p className="text-sm">{whisper.text}</p>
          <p className="text-[11px] text-white/40 mt-1">
            {whisper.handle}
            {whisper.chorus ? " · koro" : ""}
          </p>
          <button
            type="button"
            className="text-xs text-accent mt-1"
            onClick={() =>
              void run(async () => {
                await api(`/v1/kervan/whispers/${whisper.id}/upvote`, { method: "POST" });
                await refresh();
              })
            }
          >
            {kt(locale, "upvote")} · {whisper.upvotes}
          </button>
        </article>
      ))}
    </div>
  );
}

function SkyPanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const qc = useQueryClient();
  const [selected, setSelected] = useState<string | null>(null);
  const [label, setLabel] = useState("");
  const sky = useQuery({
    queryKey: ["kervan-sky"],
    queryFn: () =>
      api<{
        stars: { id: string; label: string; x: number; y: number; kind: string }[];
        bonds: { id: string; a: string; b: string; label: string }[];
        cluster_count: number;
      }>("/v1/kervan/constellation"),
  });
  async function refresh() {
    await qc.invalidateQueries({ queryKey: ["kervan-sky"] });
  }
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2 items-center">
        <button
          type="button"
          className={btn}
          onClick={() =>
            void run(async () => {
              await api("/v1/kervan/constellation/ignite", { method: "POST" });
              await refresh();
            })
          }
        >
          {kt(locale, "ignite")}
        </button>
        <span className="text-xs text-white/50">
          {sky.data?.cluster_count ?? 0} {kt(locale, "clusters")}
        </span>
        {selected && (
          <button
            type="button"
            className="text-xs text-white/60"
            onClick={() =>
              void run(async () => {
                await api(`/v1/kervan/constellation/stars/${selected}/fade`, { method: "POST" });
                setSelected(null);
                await refresh();
              })
            }
          >
            {kt(locale, "fade")}
          </button>
        )}
      </div>
      <p className="text-[11px] text-white/40">{kt(locale, "bondHint")}</p>
      {(sky.data?.stars.length ?? 0) === 0 && <p className="text-sm text-white/50">{kt(locale, "emptySky")}</p>}
      <SkyMap
        stars={sky.data?.stars ?? []}
        bonds={sky.data?.bonds ?? []}
        selected={selected}
        onStar={(id) => {
          if (selected && selected !== id) {
            void run(async () => {
              await api("/v1/kervan/constellation/bonds", {
                method: "POST",
                body: JSON.stringify({ a: selected, b: id, label: "bağ" }),
              });
              setSelected(null);
              await refresh();
            });
            return;
          }
          setSelected(id);
        }}
        onEmpty={(x, y) => {
          const name = label.trim() || side(locale, "Yeni yıldız", "New star");
          void run(async () => {
            await api("/v1/kervan/constellation/stars", {
              method: "POST",
              body: JSON.stringify({ label: name, x, y, kind: "custom" }),
            });
            setLabel("");
            await refresh();
          });
        }}
      />
      <input
        className={field}
        placeholder={kt(locale, "starLabel")}
        value={label}
        onChange={(e) => setLabel(e.target.value)}
      />
    </div>
  );
}

function WatchPanel({
  locale,
  run,
}: {
  locale: "en" | "tr" | "de" | "es";
  run: (fn: () => Promise<void>) => Promise<void>;
}) {
  const qc = useQueryClient();
  const [note, setNote] = useState("");
  const [left, setLeft] = useState(25 * 60);
  const [running, setRunning] = useState(false);
  const watch = useQuery({
    queryKey: ["kervan-watch"],
    queryFn: () =>
      api<{
        mantra_tr: string;
        mantra_en: string;
        shift_minutes: number;
        suggestions_tr: string[];
        suggestions_en: string[];
        open_oaths: number;
        sealed_capsules: number;
        stars: number;
        kept_watches: number;
        streak_days: number;
        rank_tr: string;
        rank_en: string;
      }>("/v1/kervan/watch"),
  });
  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => setLeft((value) => (value > 0 ? value - 1 : 0)), 1000);
    return () => window.clearInterval(id);
  }, [running]);
  const mm = String(Math.floor(left / 60)).padStart(2, "0");
  const ss = String(left % 60).padStart(2, "0");
  const data = watch.data;
  return (
    <div className="space-y-4 rounded-card bg-[#070b16] p-4 border border-indigo-200/10">
      <p className="font-serif italic text-2xl text-indigo-100">
        {data ? side(locale, data.mantra_tr, data.mantra_en) : "…"}
      </p>
      <p className="font-serif text-5xl tabular-nums text-white">
        {mm}:{ss}
      </p>
      <button type="button" className={btn} onClick={() => setRunning((value) => !value)}>
        {running ? kt(locale, "pauseShift") : kt(locale, "startShift")}
      </button>
      <div>
        <p className="text-xs text-white/40 mb-1">{kt(locale, "suggestions")}</p>
        {(locale === "tr" ? data?.suggestions_tr : data?.suggestions_en)?.map((line) => (
          <p key={line} className="text-sm text-white/80">
            · {line}
          </p>
        ))}
      </div>
      {data && (
        <p className="text-xs text-white/50">
          {side(locale, data.rank_tr, data.rank_en)} · {kt(locale, "streak")} {data.streak_days} · yemin {data.open_oaths} ·
          kapsül {data.sealed_capsules} · yıldız {data.stars} · nöbet {data.kept_watches}
        </p>
      )}
      <input className={field} aria-label={kt(locale, "note")} value={note} onChange={(e) => setNote(e.target.value)} />
      <button
        type="button"
        className={btn}
        onClick={() =>
          void run(async () => {
            await api("/v1/kervan/watch", { method: "POST", body: JSON.stringify({ note }) });
            setNote("");
            await qc.invalidateQueries({ queryKey: ["kervan-watch"] });
          })
        }
      >
        {kt(locale, "keepWatch")}
      </button>
    </div>
  );
}

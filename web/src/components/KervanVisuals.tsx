type Block = { key: string; label: string; count: number; kind: string };

const KIND_COLOR: Record<string, string> = {
  flexible: "#2E6BFF",
  independent: "#F59E0B",
  fixed: "#E6EBF1",
};

export function VillageBars({ blocks }: { blocks: Block[] }) {
  const shown = blocks.filter((row) => row.count > 0);
  const max = Math.max(...shown.map((row) => row.count), 1);
  return (
    <div className="space-y-1.5" aria-label="Village pulse">
      {shown.map((row) => (
        <div key={row.key} className="grid grid-cols-[148px_1fr_36px] items-center gap-2 text-[11px]">
          <span className="truncate text-white/70" title={row.label}>
            {row.label}
          </span>
          <div className="h-2 rounded-full bg-white/10 overflow-hidden">
            <div
              className="h-full rounded-full"
              style={{
                width: `${Math.max(4, (row.count / max) * 100)}%`,
                background: KIND_COLOR[row.kind] ?? "#2E6BFF",
              }}
            />
          </div>
          <span className="text-right tabular-nums text-white/80">{row.count}</span>
        </div>
      ))}
    </div>
  );
}

type Star = { id: string; label: string; x: number; y: number; kind: string };
type Bond = { id: string; a: string; b: string; label: string };

const STAR_COLOR: Record<string, string> = {
  hearth: "#F59E0B",
  will: "#5CC8FF",
  gate: "#E6EBF1",
  watch: "#A78BFA",
  human: "#34D399",
  custom: "#2E6BFF",
};

export function SkyMap({
  stars,
  bonds,
  selected,
  onStar,
  onEmpty,
}: {
  stars: Star[];
  bonds: Bond[];
  selected: string | null;
  onStar: (id: string) => void;
  onEmpty: (x: number, y: number) => void;
}) {
  const byId = new Map(stars.map((star) => [star.id, star]));
  return (
    <svg
      viewBox="0 0 100 100"
      className="w-full h-72 rounded-card bg-[radial-gradient(circle_at_50%_40%,rgba(46,107,255,0.25),transparent_55%),#05070d] cursor-crosshair"
      onClick={(event) => {
        const rect = event.currentTarget.getBoundingClientRect();
        const x = ((event.clientX - rect.left) / rect.width) * 100;
        const y = ((event.clientY - rect.top) / rect.height) * 100;
        onEmpty(Math.min(98, Math.max(2, x)), Math.min(96, Math.max(4, y)));
      }}
      role="img"
      aria-label="Constellation"
    >
      {bonds.map((bond) => {
        const a = byId.get(bond.a);
        const b = byId.get(bond.b);
        if (!a || !b) return null;
        return (
          <g key={bond.id}>
            <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="rgba(230,235,241,0.45)" strokeWidth={0.35} />
            <text x={(a.x + b.x) / 2} y={(a.y + b.y) / 2} fontSize={2.4} fill="rgba(255,255,255,0.55)" textAnchor="middle">
              {bond.label}
            </text>
          </g>
        );
      })}
      {stars.map((star) => (
        <g
          key={star.id}
          onClick={(event) => {
            event.stopPropagation();
            onStar(star.id);
          }}
          className="cursor-pointer"
        >
          <circle
            cx={star.x}
            cy={star.y}
            r={selected === star.id ? 2.6 : 1.7}
            fill={STAR_COLOR[star.kind] ?? "#2E6BFF"}
          />
          <text x={star.x + 2.2} y={star.y + 0.8} fontSize={3.1} fill="#E6EBF1">
            {star.label}
          </text>
        </g>
      ))}
    </svg>
  );
}

export function playChord(notes: number[], duration: number): void {
  const Ctx = window.AudioContext;
  if (!Ctx) return;
  const ctx = new Ctx();
  const now = ctx.currentTime;
  notes.forEach((freq, index) => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = index % 2 === 0 ? "sine" : "triangle";
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.exponentialRampToValueAtTime(0.06, now + 0.04 + index * 0.07);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now + index * 0.09);
    osc.stop(now + duration + 0.05);
  });
  window.setTimeout(() => void ctx.close(), (duration + 0.4) * 1000);
}

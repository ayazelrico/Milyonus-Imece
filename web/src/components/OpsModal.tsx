import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import { t } from "../i18n";
import { useUi } from "../store";

function readGauge(body: string, name: string): string {
  const line = body
    .split("\n")
    .find((row) => row.startsWith(name + " ") || row.startsWith(name + "{"));
  if (!line) return "—";
  const parts = line.trim().split(/\s+/);
  return parts[parts.length - 1] ?? "—";
}

export function OpsModal() {
  const { locale, setOpsOpen } = useUi();
  const metrics = useQuery({
    queryKey: ["ops-metrics"],
    queryFn: async () => {
      const response = await fetch("/metrics", { credentials: "include" });
      if (!response.ok) throw new Error(String(response.status));
      return response.text();
    },
  });
  const me = useQuery({
    queryKey: ["me"],
    queryFn: () => api<{ email: string; locale: string }>("/v1/me"),
  });
  const body = metrics.data ?? "";

  return (
    <div
      role="dialog"
      aria-label={t(locale, "ops")}
      className="fixed inset-0 z-50 flex items-end md:items-center justify-center bg-black/70 p-4"
      onClick={() => setOpsOpen(false)}
    >
      <div
        className="glass w-full max-w-lg rounded-card border border-white/15 p-5"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center justify-between gap-3">
          <h2 className="font-serif italic text-2xl">{t(locale, "ops")}</h2>
          <button type="button" className="text-sm text-white/70" onClick={() => setOpsOpen(false)}>
            {t(locale, "cancel")}
          </button>
        </div>
        <p className="mt-1 text-sm text-white/60">{t(locale, "opsHint")}</p>
        <p className="mt-3 text-xs text-white/50">
          {me.data ? `${me.data.email} · ${me.data.locale}` : ""}
        </p>
        {metrics.isError ? (
          <p className="mt-4 text-sm text-amber-200" role="alert">
            {t(locale, "opsClosed")}
          </p>
        ) : (
          <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
            {(
              [
                ["milyonus_active_users", t(locale, "opsUsers")],
                ["milyonus_active_sessions", t(locale, "opsSessions")],
                ["milyonus_turns_total", t(locale, "opsTurns")],
                ["milyonus_approvals_pending", t(locale, "opsApprovals")],
              ] as const
            ).map(([name, label]) => (
              <div key={name} className="rounded-xl bg-black/40 px-3 py-2">
                <dt className="text-white/50 text-xs">{label}</dt>
                <dd className="text-lg">{metrics.isPending ? "…" : readGauge(body, name)}</dd>
              </div>
            ))}
          </dl>
        )}
      </div>
    </div>
  );
}

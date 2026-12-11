"""Strict configuration schema for Milyonus.

ADR-009: config is validated by a strict schema. Unknown keys are a startup
error, never silently ignored — a typo must fail loud, not misconfigure a
security control. Security-relevant fields are grouped so they are easy to audit.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ProviderName = Literal["anthropic", "openai", "local"]


class _Strict(BaseModel):
    # extra="forbid" is the whole point: unknown keys raise instead of passing through.
    model_config = ConfigDict(extra="forbid")


class ProviderConfig(_Strict):
    name: ProviderName = "anthropic"
    model: str = "claude-opus-4-8"
    # A separate, cheap model used only to verify memory-promotion decisions
    # (ADR-003). Isolating it means one poisoned model call is not enough.
    verifier_model: str = "claude-haiku-4-5-20251001"
    base_url: str | None = None
    # Env var that holds the API key. Lets OpenRouter (OPENROUTER_API_KEY) or a
    # custom gateway coexist with the provider name "openai".
    api_key_env: str | None = None
    max_output_tokens: int = 4096
    # For reasoning models on OpenAI-compatible endpoints: cap hidden reasoning
    # so it cannot consume the whole output budget and leave an empty answer.
    reasoning_effort: Literal["minimal", "low", "medium", "high"] | None = None


class MemoryConfig(_Strict):
    """Verified-memory pipeline knobs. Defaults are the safe end of each range."""

    # No candidate is ever written straight to durable memory. This cannot be
    # disabled from config — it is the core guarantee, listed here for visibility.
    direct_write: Literal[False] = False
    # T3 (third-party) claims need this many independent confirmations to promote.
    t3_confirmations_required: int = Field(default=2, ge=1, le=5)
    # Unconfirmed T3 claims expire after this many days.
    t3_ttl_days: int = Field(default=14, ge=1)
    # Promotion is a security boundary, not permanent belief: promoted memory
    # decays and must be re-earned. Half-life (days) per tier — trust halves over
    # this span since the last reaffirmation. T0 (operator) never decays.
    t1_review_days: int = Field(default=180, ge=1)  # user-direct
    t2_review_days: int = Field(default=60, ge=1)  # agent-observed
    # Below this trust score an active memory is demoted back to quarantine
    # (re-validatable), so unrenewed trust falls on its own.
    trust_demote_floor: float = Field(default=0.25, ge=0.05, le=0.9)
    # T0 is the operator-authority tier. A staged T0 write requires a SECOND
    # signed `activate` AND at least this many seconds since it was staged
    # (AND-layered review gap). Time-window alone never activates T0.
    t0_review_seconds: int = Field(default=300, ge=0)
    # H2: a memory item can be reaffirmed at most once per this many hours — a
    # flood of manipulative messages can't keep resetting the decay clock.
    reaffirm_min_interval_hours: int = Field(default=24, ge=0)
    # H3: a weak (normal user) reaffirm restores trust to a ceiling that drops
    # with repetition after the 3rd; a strong (operator-signed) reaffirm -> 1.0.
    weak_reaffirm_floor: float = Field(default=0.5, ge=0.2, le=1.0)
    # H3: flag an item as anomalous once it has been reaffirmed this many times.
    reaffirm_anomaly_count: int = Field(default=5, ge=2)
    # H4: security/authority-sensitive memory decays faster (half-life * factor).
    sensitive_half_life_factor: float = Field(default=0.25, ge=0.05, le=1.0)
    # H4: if more than this share of demoted memory gets reaffirmed back, the
    # tier's half-life is likely too aggressive (surfaced by `memory stats`).
    false_positive_warn_rate: float = Field(default=0.30, ge=0.05, le=0.9)
    # Cosine similarity above which a new proposal is treated as a possible
    # rephrase of a previously rejected idea (negative-memory check).
    rephrase_similarity: float = Field(default=0.86, ge=0.5, le=0.99)
    # Vector/embedding recall layer. "hashing" is the deps-free default (lexical
    # vector, always on); "openai" uses a real embeddings endpoint; "none" turns
    # semantic recall off and falls back to substring search. Recall is always
    # read-only and trust-weighted (cosine * current_trust), so it can never let
    # a low-trust match outrank a trusted one.
    embedder: Literal["hashing", "openai", "none"] = "hashing"
    embed_model: str = "text-embedding-3-small"
    embed_dim: int = Field(default=256, ge=64, le=4096)
    embed_base_url: str | None = None
    embed_api_key_env: str | None = None
    # How many memories semantic recall returns (after trust re-ranking).
    vector_recall_k: int = Field(default=8, ge=1, le=50)
    # L1 frozen-snapshot character budgets.
    agent_profile_chars: int = Field(default=2200, ge=500)
    user_profile_chars: int = Field(default=1400, ge=500)


class SecurityConfig(_Strict):
    """Fields here gate irreversible/outward actions. Treat changes as sensitive."""

    sandbox_backend: Literal["local", "docker", "ssh", "modal", "daytona"] = "local"
    sandbox_image: str = "python:3.12-slim"
    # Gateway default is deny. Turning this on prints a loud startup warning.
    gateway_allow_all_users: bool = False
    # SSRF protection is always on and cannot be disabled; present for audit only.
    ssrf_protection: Literal[True] = True
    website_blocklist: list[str] = Field(default_factory=list)
    # Extra env var names a skill may pass through to subprocesses. Names matching
    # KEY/TOKEN/SECRET/PASSWORD/CREDENTIAL/AUTH are always blocked regardless.
    env_passthrough: list[str] = Field(default_factory=list)


class TelemetryConfig(_Strict):
    # Opt-in, off by default (open question #5 — safe default until decided).
    enabled: bool = False


class MCPServerConfig(_Strict):
    """One external MCP (Model Context Protocol) server the agent may connect to.

    Milyonus spawns the server as a stdio/JSON-RPC subprocess, lists its tools,
    and exposes them to the model namespaced as `mcp_<name>_<tool>`. Third-party
    servers are untrusted: the subprocess gets a *filtered* environment (secrets
    are stripped unless named in `env_passthrough`), their output is redacted, and
    their tools default to `caution` risk so the RiskEngine gates side effects.
    """

    name: str = Field(pattern=r"^[a-z0-9_]+$", min_length=1, max_length=40)
    # argv to launch the stdio server, e.g. ["npx","-y","@modelcontextprotocol/server-github"].
    command: list[str] = Field(min_length=1)
    enabled: bool = True
    # Env var names this specific server is allowed to receive. Secret-looking
    # names (KEY/TOKEN/SECRET/PASSWORD/CREDENTIAL/AUTH) are stripped regardless,
    # so grant a server its key only by naming it here deliberately.
    env_passthrough: list[str] = Field(default_factory=list)
    # Default risk applied to every tool this server exposes. "danger" forces an
    # approval prompt on each call; use it for servers that write or reach out.
    risk: Literal["safe", "caution", "danger"] = "caution"


# Model seats an imece run can pin to a specific provider/model. "pool" is the
# imece labor pool; council_<perspective> are the five IRADE members; the rest
# are the independent blocks. Unset seats fall back to `pool` (= [provider]).
IMECE_SEATS = (
    "pool",
    "repair",
    "framing",
    "test_design",
    "red_team",
    "evidence_audit",
    "compliance",
    "observer",
    "approval",
    "council_correctness",
    "council_risk",
    "council_user_impact",
    "council_cost_speed",
    "council_devils_advocate",
)


class ImeceConfig(_Strict):
    """Milyonus-Imece: the İmece-İRADE multi-agent run (`milyonus imece run`)."""

    # Total subagents, scaled from the 10,000 reference distribution. 17 is the
    # smallest size at which every mandatory function has at least one agent.
    agents: int = Field(default=120, ge=17, le=100_000)
    max_parallel: int = Field(default=8, ge=1, le=256)
    # Shared token pool for the whole run; the run stops cleanly when spent.
    max_tokens: int = Field(default=2_000_000, ge=10_000)
    # Held per in-flight call. 0 preserves completed-call accounting.
    token_reserve: int = Field(default=0, ge=0, le=200_000)
    max_rounds: int = Field(default=2, ge=1, le=5)
    max_clusters: int = Field(default=9, ge=1, le=50)
    approved_evidence: list[Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]] = Field(
        default_factory=list
    )
    adaptive_production: bool = False
    skip_clean_revision: bool = True
    repair_skill: str | None = None
    shortlist: int = Field(default=4, ge=1, le=12)
    pass_threshold: float = Field(default=0.6, ge=0.0, le=1.0)
    verification: Literal["model", "python"] = "model"
    # Code deliveries need isolated Python evidence at Kapı 3 unless this is
    # "allow_model" (escape hatch for configs that still want model judgement).
    code_verification: Literal["require", "auto", "allow_model"] = "require"
    sandbox_backend: Literal["docker", "macos"] = "docker"
    sandbox_image: str = "python:3.12-slim"
    test_timeout: float = Field(default=10.0, gt=0, le=120)
    agent_timeout: float = Field(default=300.0, gt=0, le=1800)
    cell_size: int = Field(default=9, ge=7, le=12)
    # Output cap per imece agent. Reasoning models need room for hidden
    # reasoning on top of the answer.
    max_output_tokens: int = Field(default=8192, ge=256, le=64_000)
    # IRADE: veto floors on safety/legal/reversibility, and escalation triggers.
    veto_floor: float = Field(default=0.5, ge=0.0, le=1.0)
    hard_veto_floor: float = Field(default=0.2, ge=0.0, le=1.0)
    spread_threshold: float = Field(default=0.15, ge=0.0, le=1.0)
    # Share of tier 0-1 decisions re-checked by the council (drift audit).
    audit_rate: float = Field(default=0.05, ge=0.0, le=1.0)
    # Non-"safe" tools imece agents may still use. Only read-only tools qualify.
    allow_tools: list[Literal["web_fetch"]] = Field(default_factory=list)
    # Per-seat models. Put each council member and the approval seat on a
    # different vendor to keep their errors uncorrelated.
    seats: dict[str, ProviderConfig] = Field(default_factory=dict)

    @field_validator("seats")
    @classmethod
    def _known_seats(cls, v: dict[str, ProviderConfig]) -> dict[str, ProviderConfig]:
        unknown = sorted(set(v) - set(IMECE_SEATS))
        if unknown:
            raise ValueError(f"unknown imece seat(s): {unknown}; valid: {list(IMECE_SEATS)}")
        return v


class MilyonusConfig(_Strict):
    """Top-level config, loaded from ~/.milyonus/config.toml."""

    provider: ProviderConfig = Field(default_factory=ProviderConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    telemetry: TelemetryConfig = Field(default_factory=TelemetryConfig)
    # External MCP servers to connect at startup. Empty by default (opt-in).
    mcp_servers: list[MCPServerConfig] = Field(default_factory=list)
    imece: ImeceConfig = Field(default_factory=ImeceConfig)

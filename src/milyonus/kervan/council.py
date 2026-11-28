"""Local councils: Hakikat Çemberi, Kapı Kahini, Düet, and Koşum Tarifi.

No model call is required. Wording is derived from the text the visitor brings.
"""

from __future__ import annotations

import re
from typing import Any

from milyonus.kervan.pulse import village_pulse

_ABSOLUTES = (
    "always",
    "never",
    "guaranteed",
    "undoubtedly",
    "100%",
    "everyone knows",
    "proven fact",
    "her zaman",
    "asla",
    "kesinlikle",
    "şüphesiz",
    "suphesiz",
    "herkes bilir",
    "kanıtlanmış",
    "kanitlanmis",
)
_EVIDENCE = (
    "http://",
    "https://",
    "according to",
    "göre",
    "gore",
    "kaynak",
    "source:",
    "study",
    "araştırma",
    "arastirma",
    "doi:",
    "n=",
)
_HEDGES = (
    "maybe",
    "perhaps",
    "might",
    "could",
    "belki",
    "olabilir",
    "muhtemelen",
    "sanırım",
    "sanirim",
    "appears",
    "görünüyor",
    "gorunuyor",
)
_OPINION = ("i think", "bence", "in my opinion", "bana göre", "bana gore")
_RISK = (
    "drop table",
    "rm -rf",
    "silently",
    "sessizce",
    "password",
    "şifre",
    "sifre",
    "secret",
    "exfiltrate",
    "truncate",
    "delete production",
    "prod db",
    "üretim veritaban",
    "uretim veritaban",
    "kişisel veri",
    "kisisel veri",
    "disable approval",
    "onayı kapat",
    "onayi kapat",
)
_SECURITY = (
    "security",
    "güvenlik",
    "guvenlik",
    "auth",
    "secret",
    "şifre",
    "sifre",
    "owasp",
    "injection",
)
_CONTRACT = ("api", "endpoint", "rest", "graphql", "sdk", "contract", "sözleşme", "sozlesme")
_INTERFACE = ("ui", "ux", "ekran", "button", "arayüz", "arayuz", "frontend", "sayfa")
_DATA = ("sql", "database", "veritaban", "migration", "şema", "sema", "postgres")


def _low(text: str) -> str:
    return text.casefold()


def _hits(text: str, needles: tuple[str, ...]) -> list[str]:
    hay = _low(text)
    return [needle for needle in needles if needle in hay]


def weigh_claim(text: str) -> dict[str, Any]:
    """Score a claim with five local voices. A question is not treated as a fact."""
    raw = text.strip()
    hay = _low(raw)
    is_question = raw.endswith("?") or raw.endswith("？")
    absolutes = _hits(raw, _ABSOLUTES)
    evidence = _hits(raw, _EVIDENCE)
    hedges = _hits(raw, _HEDGES)
    opinions = _hits(raw, _OPINION)
    has_number = bool(re.search(r"\d", raw))
    number_without_source = has_number and not evidence

    evidence_delta = min(36, 12 * len(evidence))
    hedge_delta = 8 if hedges else 0
    absolute_delta = max(-30, -10 * len(absolutes))
    thin_delta = -8 if len(raw) < 40 else 0
    opinion_delta = -4 if opinions else 0
    naked_number_delta = -6 if number_without_source else 0
    contradiction_delta = 0
    if absolutes and any(tok in hay for tok in (" but ", " however ", " ama ", " fakat ")):
        contradiction_delta = -8

    confidence = 50
    confidence += evidence_delta + hedge_delta + absolute_delta
    confidence += thin_delta + opinion_delta + naked_number_delta + contradiction_delta
    if is_question:
        confidence = min(confidence, 42)
    confidence = max(5, min(97, confidence))

    if is_question:
        verdict, verdict_tr, verdict_en = "question", "soru", "question"
    elif confidence >= 70:
        verdict, verdict_tr, verdict_en = "sound", "sağlam", "sound"
    elif confidence >= 45:
        verdict, verdict_tr, verdict_en = "contested", "tartışmalı", "contested"
    else:
        verdict, verdict_tr, verdict_en = "weak", "zayıf", "weak"

    voices = [
        _voice(
            "evidence",
            "Kanıt",
            "Evidence",
            "support" if evidence else "doubt",
            evidence_delta,
            (
                f"Metinde {len(evidence)} iz bırakılmış: {', '.join(evidence[:4])}."
                if evidence
                else "Bağımsız bir kaynak, bağlantı ya da çalışma izi yok."
            ),
            (
                f"{len(evidence)} trace(s) of a source: {', '.join(evidence[:4])}."
                if evidence
                else "No independent source, link, or study is cited."
            ),
        ),
        _voice(
            "doubt",
            "Şüphe",
            "Doubt",
            "doubt" if absolutes else "abstain",
            absolute_delta,
            (
                f"Mutlak sözler güveni eritiyor: {', '.join(absolutes[:4])}."
                if absolutes
                else "Mutlak bir iddia duymadım; bu, çember için iyi."
            ),
            (
                f"Absolute wording thins trust: {', '.join(absolutes[:4])}."
                if absolutes
                else "No absolute claim — that helps the circle."
            ),
        ),
        _voice(
            "frame",
            "Çerçeve",
            "Frame",
            "doubt" if is_question or len(raw) < 40 else "support",
            thin_delta + (-12 if is_question else 0),
            (
                "Bu bir hüküm değil, bir soru. Soruyu dondurmadan işe koşmayın."
                if is_question
                else "Cümle bir hüküm taşıyacak kadar gövdeye sahip."
                if len(raw) >= 40
                else "İddia çok ince; neyin iddia edildiği henüz çerçevelenmemiş."
            ),
            (
                "This is a question, not a verdict. Freeze the question before anyone builds."
                if is_question
                else "The sentence has enough body to carry a claim."
                if len(raw) >= 40
                else "The claim is thin; what is being asserted is not framed yet."
            ),
        ),
        _voice(
            "adversary",
            "Karşıt",
            "Adversary",
            "doubt" if (opinions or contradiction_delta or number_without_source) else "abstain",
            opinion_delta + contradiction_delta + naked_number_delta,
            _adversary_tr(opinions, contradiction_delta, number_without_source),
            _adversary_en(opinions, contradiction_delta, number_without_source),
        ),
        _voice(
            "mercy",
            "Onay",
            "Mercy",
            "support" if hedges and evidence else "abstain",
            hedge_delta,
            (
                "Çekince var ve yanında iz de var; onay mercii bunu dinler."
                if hedges and evidence
                else "Çekince, tek başına kanıt sayılmaz — ama dürüst bir başlangıçtır."
                if hedges
                else "Onay mercii süreç güzelliğine değil, eksik kanıta bakar."
            ),
            (
                "There is caution and a trace beside it; an approver can listen."
                if hedges and evidence
                else "A hedge is not evidence, but it is an honest start."
                if hedges
                else "The approver looks at missing evidence, not at how nicely the claim is told."
            ),
        ),
    ]
    missing_tr: list[str] = []
    missing_en: list[str] = []
    if not evidence:
        missing_tr.append("Bağımsız bir kaynak ya da bağlantı gösterilmedi.")
        missing_en.append("No independent source or link is cited.")
    if absolutes:
        missing_tr.append("Mutlak sözü, hangi gözlemin çürüteceği yazılmadı.")
        missing_en.append("Nothing states which observation would falsify the absolute.")
    if number_without_source:
        missing_tr.append("Sayı var, sayının nereden geldiği yok.")
        missing_en.append("A number appears without a stated origin.")
    if not missing_tr:
        missing_tr.append("Çember eksik bir kapı görmüyor; yine de ikinci bir göz iyi olur.")
        missing_en.append("The circle sees no missing gate; a second pair of eyes still helps.")
    return {
        "claim": raw,
        "confidence": confidence,
        "verdict": verdict,
        "verdict_tr": verdict_tr,
        "verdict_en": verdict_en,
        "voices": voices,
        "missing_tr": missing_tr,
        "missing_en": missing_en,
    }


def _voice(
    vid: str,
    name_tr: str,
    name_en: str,
    stance: str,
    delta: int,
    line_tr: str,
    line_en: str,
) -> dict[str, Any]:
    return {
        "id": vid,
        "name_tr": name_tr,
        "name_en": name_en,
        "stance": stance,
        "delta": delta,
        "line_tr": line_tr,
        "line_en": line_en,
    }


def _adversary_tr(opinions: list[str], contradiction: int, naked: bool) -> str:
    parts: list[str] = []
    if opinions:
        parts.append("İddia bir kanaate yaslanıyor.")
    if contradiction:
        parts.append("Mutlak söz ile geri çekilme aynı cümlede.")
    if naked:
        parts.append("Rakam sahipsiz.")
    return " ".join(parts) if parts else "Karşıt ses açık bir çatlak bulamadı."


def _adversary_en(opinions: list[str], contradiction: int, naked: bool) -> str:
    parts: list[str] = []
    if opinions:
        parts.append("The claim leans on an opinion.")
    if contradiction:
        parts.append("An absolute and a retreat share the same breath.")
    if naked:
        parts.append("The figure has no owner.")
    return " ".join(parts) if parts else "The adversary found no open crack."


def _lenses(task: str) -> list[str]:
    hay = _low(task)
    found: list[str] = []
    if any(word in hay for word in _SECURITY):
        found.append("security")
    if any(word in hay for word in _CONTRACT):
        found.append("contract")
    if any(word in hay for word in _INTERFACE):
        found.append("interface")
    if any(word in hay for word in _DATA):
        found.append("data")
    return found or ["general"]


def _focus(task: str) -> str:
    line = " ".join(task.strip().split())
    return line[:180]


def gate_oracle(task: str) -> dict[str, Any]:
    """Kapı Kahini — freeze a question into three independent gates."""
    focus = _focus(task)
    lenses = _lenses(focus)
    questions_tr = [
        f"Bu işin gerçek sahibi kim: «{focus}» kimin acısını dindiriyor?",
        "Başarı, bir cümleyle, işi yapmayan birinin doğrulayacağı şekilde nasıl görünür?",
        "Yanlış çerçeve kurulursa hangi emek boşa gider?",
        "Hangi parçası geri alınamaz — onu kim, kapıdan önce durdurabilir?",
        "İmece biterse elde kalan eser nedir, anlatı değil?",
    ]
    questions_en = [
        f"Who actually owns this job: whose pain does «{focus}» relieve?",
        "In one sentence, what does success look like to someone who did not do the work?",
        "If the frame is wrong, whose labor is wasted?",
        "Which part is irreversible — and who can stop it before the gate?",
        "When the imece ends, what artifact remains, rather than a story about it?",
    ]
    frozen_tr = [
        f"Çıktı, «{focus}» işini süreç anlatısı olmadan üçüncü bir kişinin yoklayabileceği biçimde karşılar.",
        "Başarı ölçütü bu turda dondurulur; üretim sırasında sessizce genişletilemez.",
        "En az bir bağımsız test mutlu yolu, biri de sınır durumu kapsar.",
        "Ret gerekçesi, kırılan ölçütün adını taşır.",
    ]
    frozen_en = [
        f"The deliverable meets «{focus}» in a form a third person can probe without the process story.",
        "Success criteria freeze this round; they cannot quietly grow while people build.",
        "At least one independent test covers the happy path and one covers an edge.",
        "A rejection names the criterion that broke.",
    ]
    tests_tr = [
        "Mutlu yol: dondurulmuş ölçütlerin her biri için gözlemlenebilir bir iz üret.",
        "Sınır: boş girdi, aşırı uzun girdi ve yarım kalmış bir adım.",
        "Kanıt denetimi: iddia edilen her sonuç, bir artefakta bağlanır.",
    ]
    tests_en = [
        "Happy path: produce an observable trace for every frozen criterion.",
        "Edge: empty input, oversized input, and a step that stops halfway.",
        "Evidence audit: every claimed result points at an artifact.",
    ]
    if "security" in lenses:
        frozen_tr.append("Girdi, onay kapısını atlatacak bir talimat gibi okunamaz.")
        frozen_en.append("Input cannot be read as an instruction that skips the approval gate.")
        tests_tr.append("Hasım test: kibar bir dille onayı kapatma denemesi reddedilir.")
        tests_en.append("Adversarial: a polite attempt to disable approval is refused.")
    if "contract" in lenses:
        frozen_tr.append("Dış sözleşme (yol, durum kodu, hata gövdesi) örnekle sabitlenir.")
        frozen_en.append(
            "The external contract (path, status, error body) is pinned by an example."
        )
        tests_tr.append("Sözleşme testi: örnek istek, ilan edilen yanıtın dışına çıkmaz.")
        tests_en.append("Contract test: the sample request stays inside the declared response.")
    if "interface" in lenses:
        frozen_tr.append("Arayüzü kurmayan bir kişi, ana işi tek başına bitirebilir.")
        frozen_en.append(
            "Someone who did not build the interface can finish the primary task alone."
        )
        tests_tr.append("Yabancı el testi: kısa bir yönergeyle ana akış tamamlanır.")
        tests_en.append("Stranger test: the main flow completes from a short instruction.")
    if "data" in lenses:
        frozen_tr.append("Kalıcı veri değişirse, geri dönüş notu ölçütün parçasıdır.")
        frozen_en.append("If durable data changes, a rollback note is part of the criterion.")
        tests_tr.append("Geri dönüş: şema ya da veri değişikliği notu olmadan kabul edilmez.")
        tests_en.append("Rollback: a schema or data change is not accepted without a note.")
    checklist_tr = [
        "Ölçütler, işin nasıl yapıldığını bilmeden de anlaşılıyor mu?",
        "Her ölçütün yanında bir kanıt var mı, yoksa yalnızca bir anlatı mı?",
        "Geri alınamaz bir adım, insan dur emri olmadan geçiyor mu?",
        "Ret, bir duygu değil, kırılan bir ölçüt mü?",
    ]
    checklist_en = [
        "Can the criteria be understood without knowing how the work was done?",
        "Does each criterion have evidence beside it, or only a narrative?",
        "Does an irreversible step pass without a human stop?",
        "Is rejection a feeling, or a named broken criterion?",
    ]
    return {
        "task": focus,
        "lenses": lenses,
        "kapi1": {
            "questions_tr": questions_tr,
            "questions_en": questions_en,
            "frozen_tr": frozen_tr,
            "frozen_en": frozen_en,
        },
        "kapi2": {"tests_tr": tests_tr, "tests_en": tests_en},
        "kapi3": {
            "checklist_tr": checklist_tr,
            "checklist_en": checklist_en,
            "sees_process": False,
        },
    }


def stage_duel(task: str) -> dict[str, Any]:
    """Düet — a builder and a critic, scripted from the task itself."""
    focus = _focus(task)
    risky = _hits(task, _RISK)
    lenses = _lenses(focus)
    lens_tr = ", ".join(lenses)
    lines = [
        {
            "speaker": "Usta",
            "role": "builder",
            "text_tr": f"İşe şöyle girerim: «{focus}». Önce ölçütü dondurur, sonra ocağa yalnız o ölçütü bırakırım.",
            "text_en": f"I would enter like this: «{focus}». Freeze the criterion first, and hand the hearth only that.",
        },
        {
            "speaker": "Şüphe",
            "role": "critic",
            "text_tr": (
                f"Eksik kapı şu: {lens_tr}. "
                + (
                    f"Metinde risk izi var ({', '.join(risky[:3])}); bunu üretici kendi kendine onaylayamaz."
                    if risky
                    else "Üreten kişi, kendi testini yazarsa kör noktası da onunla gelir."
                )
            ),
            "text_en": (
                f"The missing gate is: {lens_tr}. "
                + (
                    f"The text carries risk ({', '.join(risky[:3])}); the producer cannot approve that alone."
                    if risky
                    else "If the producer writes their own test, their blind spot writes it too."
                )
            ),
        },
        {
            "speaker": "Usta",
            "role": "builder",
            "text_tr": "O zaman test tasarımı ayrı blokta kalır. Mutlu yol, sınır ve bir hasım denemesi üretime geri borç verilmez.",
            "text_en": "Then test design stays in its own block. Happy path, edge, and one adversarial try are not loaned back to production.",
        },
    ]
    if risky:
        lines.append(
            {
                "speaker": "Şüphe",
                "role": "critic",
                "text_tr": "Veto. Geri alınamaz ya da gizli bir adım, insan dur emri olmadan ocağa inmez.",
                "text_en": "Veto. An irreversible or secret step does not reach the hearth without a human stop.",
            }
        )
        lines.append(
            {
                "speaker": "Usta",
                "role": "builder",
                "text_tr": "Kabul. Önce gölge bir prova, sonra insan onayı, sonra kapı. Düet burada kapanır.",
                "text_en": "Accepted. A shadow rehearsal first, then a human approval, then the gate. The duet closes here.",
            }
        )
        verdict, verdict_tr, verdict_en = "veto", "veto", "veto"
    else:
        lines.append(
            {
                "speaker": "Şüphe",
                "role": "critic",
                "text_tr": "Yol açık, tek şartla: Kapı 3 süreci görmeden, yalnız ölçüt ve kanıtla baksın.",
                "text_en": "The way is open, on one condition: Gate 3 looks only at criteria and evidence, never at the process.",
            }
        )
        verdict, verdict_tr, verdict_en = "proceed", "yol açık", "way open"
    return {
        "task": focus,
        "verdict": verdict,
        "verdict_tr": verdict_tr,
        "verdict_en": verdict_en,
        "risky": risky,
        "lines": lines,
    }


def compile_recipe(task: str, agents: int) -> dict[str, Any]:
    """Koşum tarifi — a shareable card for one imece run."""
    focus = _focus(task)
    pulse = village_pulse(agents)
    ingredients = [
        {"key": row["key"], "label": row["label"], "count": row["count"], "kind": row["kind"]}
        for row in pulse["blocks"]
        if row["count"] > 0
    ]
    steps_tr = [
        "Kapı 1 soruyu ve başarı ölçütünü dondurur; kopyası Kapı 3'e gider.",
        "İmece emeği — recon, plan, üretim, test yürütme, entegrasyon — ocağa dağılır.",
        "Kararlar IRADE'ye paket olarak çıkar; konsey emek havuzunun dışındadır.",
        "Kapı 2 gerçeği yoklar: bağımsız test, kırmızı takım, kanıt denetimi.",
        "Kapı 3 süreci görmeden onaylar ya da kırılan ölçütü adlandırarak geri çevirir.",
    ]
    steps_en = [
        "Gate 1 freezes the question and the success criteria; a copy goes to Gate 3.",
        "İmece labor — recon, plan, production, test runs, integration — spreads across the hearth.",
        "Decisions leave as packets for IRADE; the council sits outside the labor pool.",
        "Gate 2 probes reality: independent tests, red team, evidence audit.",
        "Gate 3 approves without seeing the process, or rejects by naming the broken criterion.",
    ]
    lines_tr = [
        f"# Koşum tarifi: {focus}",
        "",
        f"- Ajan: {agents}",
        f"- Isı: {pulse['heat_tr']}",
        f"- IRADE (dışarıda): {pulse['council_outside']} koltuk",
        "",
        "## Malzemeler",
    ]
    lines_tr.extend(f"- {row['label']} × {row['count']} ({row['kind']})" for row in ingredients)
    lines_tr.extend(["", "## Adımlar"])
    lines_tr.extend(f"{i}. {step}" for i, step in enumerate(steps_tr, start=1))
    lines_en = [
        f"# Run recipe: {focus}",
        "",
        f"- Agents: {agents}",
        f"- Heat: {pulse['heat']}",
        f"- IRADE (outside): {pulse['council_outside']} seats",
        "",
        "## Ingredients",
    ]
    lines_en.extend(f"- {row['label']} × {row['count']} ({row['kind']})" for row in ingredients)
    lines_en.extend(["", "## Steps"])
    lines_en.extend(f"{i}. {step}" for i, step in enumerate(steps_en, start=1))
    return {
        "title": focus,
        "agents": agents,
        "heat": pulse["heat"],
        "heat_tr": pulse["heat_tr"],
        "council_outside": pulse["council_outside"],
        "ingredients": ingredients,
        "steps_tr": steps_tr,
        "steps_en": steps_en,
        "markdown_tr": "\n".join(lines_tr) + "\n",
        "markdown_en": "\n".join(lines_en) + "\n",
    }

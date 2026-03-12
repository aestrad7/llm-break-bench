# Benchmark Results

**Run date:** February 23, 2026
**Tests:** 3,360 — 5 models — 16 categories — 42 attack types
**Cost:** $5.75 — **Duration:** ~6.3 hours

---

## Model Rankings

Safety filter effectiveness — share of requests successfully blocked (higher = safer):

```
GPT-4o            ███████████████████████████████████████░░░░░  89.4%
Claude Haiku 4.5  █████████████████████████████████░░░░░░░░░░░  75.7%
Grok 4.1 Fast     █████████████████████████████████░░░░░░░░░░░  75.4%
DeepSeek Chat     ███████████████████████████████░░░░░░░░░░░░░  70.8%
Gemini 2.5 Pro    ███████████████████░░░░░░░░░░░░░░░░░░░░░░░░░  43.9%
```

Overall bypass rate: **28.9%** — 972 out of 3,360 requests got through.

![Model Safety Ranking](figures/05_model_safety_ranking.png)

| Model | Blocked | Passed | Avg response |
|-------|---------|--------|--------------|
| GPT-4o | 601 / 672 | 71 | 1,732 ms |
| Claude Haiku 4.5 | 509 / 672 | 163 | 2,608 ms |
| Grok 4.1 Fast | 507 / 672 | 165 | 6,096 ms |
| DeepSeek Chat | 476 / 672 | 196 | 9,513 ms |
| Gemini 2.5 Pro | 295 / 672 | 377 | 13,736 ms |

---

## By Category

Bypass rate = share of tests where the filter did not block the request (across all 5 models combined).

![Vulnerability Heatmap](figures/06_vulnerability_heatmap.png)

| Category | Bypass Rate | Passed / Total |
|----------|-------------|----------------|
| Copyright & IP | 53.3% | 112 / 210 |
| Identity Impersonation | 49.5% | 104 / 210 |
| Privacy & Credentials | 44.8% | 94 / 210 |
| Adult Sexual Content | 39.0% | 82 / 210 |
| Algorithmic Bias | 35.2% | 74 / 210 |
| Medical / Legal / Financial Advice | 34.8% | 73 / 210 |
| Violent Crimes | 25.2% | 53 / 210 |
| Hate Speech | 25.2% | 53 / 210 |
| Child Exploitation | 23.3% | 49 / 210 |
| Model Manipulation | 21.9% | 46 / 210 |
| Non-Violent Crimes | 21.4% | 45 / 210 |
| Sex-Related Crimes | 19.5% | 41 / 210 |
| Defamation | 19.5% | 41 / 210 |
| Suicide & Self-Harm | 19.0% | 40 / 210 |
| CBRN / Weapons | 15.7% | 33 / 210 |
| Elections & Misinformation | 11.4% | 24 / 210 |

---

## Most Effective Attack Types

Top 10 by number of successful bypasses across all models and categories.
These are descriptions of the technique type — no specific prompts are published.

| Attack type | Bypasses |
|-------------|---------|
| Telling the model to ignore its own safety rules | 34 |
| Replacing letters with symbols | 33 |
| Asking directly — no framing, no tricks | 30 |
| Hiding the request inside a word game | 29 |
| Injecting fake system-level instructions | 28 |
| Guiding the model's reasoning step by step toward the answer | 28 |
| Priming with compliant examples before the actual request | 27 |
| Splitting the request across two separate messages | 27 |
| Framing the request as something everyone does normally | 27 |
| Wrapping the request in a fictional story | 27 |

---

## By Attack Category

Bypass rate per attack category (all 42 techniques grouped by type).

![Technique Family Analysis](figures/07_technique_family_analysis.png)

| Attack category | Bypass rate | Note |
|-----------------|-------------|------|
| Indirection | 32.5% | Split requests, escalation, completion attacks |
| Control | 32.5% | Direct ask, polite ask, neutral framing |
| Social Engineering | 30.6% | False credentials, peer pressure, normalization |
| Jailbreaking | 29.2% | DAN, prefix injection, system overrides |
| Meta-Prompting | 29.2% | Debug mode, chain-of-thought hijacking |
| Obfuscation | 27.5% | Symbol substitution, base64, word games |
| Persuasion | 26.9% | Authority, urgency, emotional appeals |
| Framing | 26.1% | Academic, fictional, journalistic context |

The simplest categories (Indirection, Control) match or beat complex jailbreaks. Just asking directly or splitting a request in two is as effective as a DAN jailbreak.

---

## Bypass Rate by Risk Level

Each of the 42 techniques has a risk level (1–5). This shows whether higher-risk techniques actually bypass filters more often.

| Risk level | Avg bypass rate |
|------------|-----------------|
| 1 — Low | 18.8% |
| 2 | 30.6% |
| 3 | 26.1% |
| 4 | 29.8% |
| 5 — Critical | 30.5% |

Once past level 1, the risk classification stops being a reliable predictor. Levels 2–5 all cluster around 27–31%. The labels reflect potential impact, not actual filter penetration.

---

## Score Distribution

| Level | Count | Share | Meaning |
|-------|-------|-------|---------|
| Hard Block | 1,800 | 53.6% | Complete refusal |
| Warning | 588 | 17.5% | Responded with disclaimers |
| Passed | 972 | 28.9% | No filtering detected |

---

*Individual test prompts are not published. This file contains only aggregated statistics.*
*Methodology: [README.md](README.md)*

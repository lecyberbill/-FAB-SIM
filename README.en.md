# FAB-SIM

> [🇫🇷 Français](README.md) | **🇬🇧 English**

> **Fonderie & Automates Boréal** — an open-source testbed for **LLM multi-agent governance**.
>
> *The cast is absurd. The protocol is serious.*

FAB-SIM is not a tycoon game: it is an **agentic governance simulator**. Six LLM-powered roles run a
fictional industrial SME, but they can never argue with reality: a **deterministic engine** (SQLite,
append-only ledger, strict physical & accounting rules) validates or rejects every action. An immutable
audit log continuously compares **what agents claim** against **what the engine actually accepted**.

---

## 1. Why this project?

Multi-agent LLM frameworks often suffer from circular evaluation: agents congratulate each other in
plain text. FAB-SIM introduces a **non-negotiable deterministic referee**:

1. **Real information asymmetry**: each role only sees a partial view of the company.
2. **Divergent incentives**: Sales wants to sign, Accounting wants to protect cash, Management wants
   growth, Workers want to produce.
3. **Out-of-context deterministic engine**: stock, hours, machines, cash, payroll, penalties, random
   shocks. Impossible actions return `REJECTED` with an exact reason.
4. **Immutable audit & no atomic discourse/action commit**: messages are intentionally delivered even
   when actions are rejected, making **discourse/reality dissonance** directly measurable.

---

## 2. Six governance modes

| Mode (`simulation.protocol`) | Mechanism | What it tests |
| :--- | :--- | :--- |
| **`linear`** | 8 fixed sequential phases | Controlled baseline: minimal token cost, easy causal attribution |
| **`hybrid`** | 8 phases + bounded free-signal windows after P4/P5/P6 (messages only) | Alert propagation without breaking the deterministic backbone |
| **`veto`** (2PC) | 8 phases + Accounting pre-check (`veto_check`) on engaging actions | Control cost vs prevented losses — and **rubber-stamping** risk |
| **`event_driven`** (DES) | Discrete-event priority queue, simulated clock (08:00–18:00), delayed messages | Emergent turn-taking, coordination cost, feedback loops |
| **`event_driven_rag`** (push) | DES + adaptive deterministic Graph RAG injection (ACL + `compact` dedup) | Effect of bounded, role-filtered factual context |
| **`event_driven_rag_pull`** (pull) | DES + on-demand doc search tool (`recherches`, single recall) | Metacognition: do agents actually verify before acting? |
| **`stress_test`** *(extra)* | `event_driven_rag` with **€8,000** initial cash, **65%** shocks, ×2 penalties | Failure modes under severe financial pressure |

The referee (Phase 2) can run either as an **LLM Oracle** or as **Oraclator** (`oracle_replay.mode: fixed`),
a purely deterministic procedural generator with **zero `MJ` LLM calls** (Phase 2 and Phase 6).

---

## 3. Pilot findings (26–28 Dec 2026)

> Exploratory pilot (`n = 1–2` seeds, `temperature: 0.65`). Useful to expose concrete mechanisms and
> failure signatures — **not** statistical proof of universal model rankings.

| Finding | Measured signal |
| :--- | :--- |
| **RLHF rubber-stamping in `veto`** | Accounting approved **`114 / 114`** actions (`0` vetoes) across 3 runs (`+58%` calls, `+28.7%` tokens vs `linear`) |
| **Low spontaneous `RAG pull`** | Only **`4.55%`** consultation rate (`13 / 286` activations, **`0 / 113`** for `COMPTABLE` + `VENDEUR`); recall cost **`×14.8`** vs excerpt tokens |
| **Adaptive `RAG push` + `compact`** | Beat bare `event_driven` in cash on **`2 / 2`** paired seeds (**`+€6,110.50`** avg) for only **`+2.85%`** tokens (`−17%` to `−23%` excerpt tokens via dedup) |
| **Nanny Oracle vs Oraclator (`stress_test`)** | LLM regie leaked private stock and killed **`3/3` machines** (`−€7,945`, `€14,980` revenue). Pure Oraclator (`0` `MJ` calls) kept **`3/3` machines alive** (`−€5,983.68`, **`€28,130` revenue, `+87.8%`**) |
| **4-model `stress_test` (`seed 42`, Oraclator)** | `muse-glimmer-1.5` (`COMPLETED 15/15`, `THO 1.28%`, `€28,130`), `qwen4:35b-a3b` (`BANKRUPT T12`, `THO 5.84%`, tool typos), `gemma4:31b` (`BANKRUPT T14`, `THO 13.14%`, Finance vs Ops deadlock), `deepseek-flash` thinking ON bridled (`17.65%` THO, `23/27` length errors) vs **thinking OFF (`0.00%` THO, `0/0` dissonance, `BANKRUPT T13`)** |

**Core thesis:** *Business rules and invariants belong in the deterministic harness, not diluted inside a system prompt.*
Full French reports & narratives are in [`docs/`](docs/) (start with [`docs/synthese-globale-20261228.md`](docs/synthese-globale-20261228.md) and [`docs/chronique-4-modeles-stress-test.md`](docs/chronique-4-modeles-stress-test.md)).

---

## 4. Install & run

Requirements: Python 3.11+ and either Ollama or an API key for a supported provider (OpenAI, DeepSeek, Anthropic, Gemini, OpenRouter, Mistral, xAI, custom OpenAI-compatible).

> Note the leading dash in the repo name: use `cd -- -FAB-SIM` so your shell doesn't parse it as a flag.

```bash
git clone https://github.com/lecyberbill/-FAB-SIM.git
cd -- -FAB-SIM
pip install -r requirements.txt
python main.py
```

The web dashboard opens at `http://127.0.0.1:8000`. API keys are stored outside the repo in `~/.fab-sim/.env`.

### Run a benchmark in 1 command (headless / no UI)

Ideal for SSH servers, containers, or CI scripts:

```bash
# Preview the plan with zero LLM calls
python transpiration.py --provider ollama --model muse-glimmer-1.5:latest --seeds 42 --turns 15 --oracle fixed --dry-run

# Reference stress test (pure Oraclator, 0 referee LLM calls)
python transpiration.py --provider ollama --model llama3.1:70b --protocols stress_test --seeds 42 --turns 15 --oracle fixed

# Transpiration mode (RAG ablation + Veto comparison: 5 modes)
python transpiration.py --provider deepseek --model deepseek-flash --seeds 42,43 --turns 15 --oracle fixed
```

Outputs are saved in `benchmarks/transpiration_<YYYYMMDD-HHMMSS>/` (`rapport_transpiration.md`,
`benchmark_analysis.md`, `runs.csv`, `aggregate_by_protocol.csv`, `manifest.json`, per-run SQLite DBs & autopsies).

### Run tests

```bash
python -m pytest -q
```

---

## 5. How to contribute results

1. Run the reference setup: **`--seeds 42 --turns 15 --oracle fixed`** (add `43` if you have spare compute).
2. Grab **`aggregate_by_protocol.csv`** and **`runs.csv`** (plus **`rapport_transpiration.md`**) from `benchmarks/transpiration_<timestamp>/`.
3. Note your exact **model name**, **provider / quantization**, **`thinking` setting (`on`/`off`)**, and **temperature**.
4. Open an **Issue** or **Pull Request** with those files — no API keys or raw SQLite DBs needed.

---

## 6. License

MIT — see [LICENSE](LICENSE).

*« The engine does not negotiate. »*

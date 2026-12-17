# 01 — Research Foundations & Source Provenance

This repository operationalizes ideas from Rachel Thomas's two-part fast.ai essay series (December 2026), adapted from her invited keynote at the **NeurIPS Education Track 2026**.

## Primary Sources

1. **Part 1:** Rachel Thomas, *"AI Undermines Decades of Research on Effective Problem Solving"* (December 9, 2026)
   - URL: https://www.fast.ai/posts/2026-12-09-problem-finding/
   - Subtitle: *Problem-solving research from biology, art, & industrial design contradicts our current AI trajectory*
2. **Part 2:** Rachel Thomas, *"AI Undermines Decades of Research on Human Happiness"* (December 15, 2026)
   - URL: https://www.fast.ai/posts/2026-12-15-ai-miserable/
   - Subtitle: *Understanding why the current AI trajectory is making you miserable*

*(Both essays credit Nathan Cooper for introducing Rachel Thomas to the problem-finding and design-fixation literature, and Jeremy Howard for feedback on drafts.)*

---

## Core Findings Directly Cited in the Essays

### 1. Problem Finding vs. Problem Solving (Getzels & Csikszentmihalyi, 1960s)
- Students at the School of the Art Institute of Chicago were given **1 hour** to draw a sketch choosing from **27 objects**.
- Half quickly picked objects and began sketching (*problem solvers*). The other half spent much longer rearranging, swapping objects/materials, erasing, and starting over—some using up to **50 of 60 minutes** to explore before rushing the sketch (*problem finders*).
- A board of art critics rated the problem finders' work more original and aesthetically compelling. Five years after graduation, they had more successful art careers, while those who rushed straight into sketching were the most likely to have left the field.
- **Design implication in this repo:** Stage 1 (`01-anchor.md`) and Stage 3 (`human-frames.md` + `blind-framer`) deliberately protect exploratory time *before* solution generation unlocks.

### 2. Searching for Evidence vs. Searching for a Hypothesis (Molecular Biology Study)
- Participants were primed to think about activator genes (knocking out an activator stops enzyme production), then given an anomaly where enzyme production never stops.
- Participants who framed it narrowly as *"which gene is the activator?"* ran failed experiments and got stuck.
- Those who asked the broader question (*"what explains the anomaly?"*) shifted from activation to realizing **inhibition** was operating.
- **Design implication:** `blind-framer` requires at least **two frames with `inverts_obvious: true`**, and `frame-falsifier` hunts disconfirming evidence and residual anomalies rather than confirmation.

### 3. Co-Evolution of Problem & Solution Spaces (Maher & Poon, 1994; Dutch Train Litter-Bin Study)
- Cited paper: *"Modelling Design Exploration as Co-Evolution"*, Maher and Poon (1994).
- Extended in a study of professional industrial designers tasked with designing litter bins for a Dutch train—showing continuous back-and-forth where the problem space and solution space evolve in tandem.
- Quoted concern from Part 1: current approaches to AI *"may be optimizing confidently in a subspace that does not contain what we most need to find, while filtering out exploratory work from which unexpected solutions have historically emerged."*
- **Diogo Almeida** (co-founder, TypeSafe AI), riffing on Rich Sutton's *"The Bitter Lesson"*: *"What good is progress if you're not doing the right task in the first place!"*
- **Design implication:** Stage 5 (`05-probes/`) deliberately dips into low-fidelity Solution space (`t`) to expose hidden constraints and bounce back to Problem space (`t+1`).

### 4. Automation (Delegation) vs. Collaboration Agents (Arvind Narayanan, ICML 2026)
- Princeton Professor Arvind Narayanan (`@random_walker`) distinguishes **delegation/automation agents** (well-defined tasks with upfront specs) from **collaboration agents** (evolving goals such as problem finding).
- Quote cited in Part 1 (ICML 2026 invited talk): *"Properties like reliability that are very important for automation agents could actually be a hindrance for a collaboration agent… Automation agents and collaboration agents should be trained, scaffolded, and evaluated differently."*
- Rachel Thomas also links this to her 2018 AutoML essay series and ICML 2019 keynote (*augment, not automate*) and fast.ai/Answer.AI's **SolveIt** environment (small iterative steps).
- **Design implication:** Distinct roles, context boundaries, and evaluation rules—locking delegation/solver work behind Stage 6 (`definition-gate`).

### 5. Self-Determination Theory: Mastery, Autonomy, and Connection (Part 2)
- Humans derive fulfillment from **mastery, autonomy, and connection**; current AI defaults erode all three.
- Referenced keynote by Jeremy Howard: *"Growing on Purpose: The work that makes you."*
- Anecdotes noted in Part 2: *"Agent Psychosis"* (a developer burning excessive tokens over two sleepless months building projects that weren't useful), open-source isolation from AI-generated code floods, and engineers frustrated by models imposing unrequested constraints (e.g., backwards compatibility on a 2-hour-old project with zero users).
- **Design implication:** Mandatory `## Excluded Constraints (Non-Goals)` section in `06-brief.md`.

### 6. Limits of Prompt Steering Against Pre-Training & RLHF Priors (Google Researchers' Study)
- Quote cited in Part 2: *"There are limits to how much you can push the behavior of generative AI away from the core principles that were ingrained into it during the pre-training and instruction tuning phases of its development."*
- **Design implication:** Do **not** trust soft system prompts alone (*"don't jump to solutions"*). Enforce boundaries via separate subprocesses, allow-listed temp directories, static templates, and deterministic post-run linters.

### 7. The Outsource-to-Understanding Continuum
- Rachel Thomas contrasts outsourcing parallel parking via a rear-facing camera (acceptable de-skilling) with writing essays/talks (essential for sharpening one's own thinking and showing respect for readers).
- Cited paper title: *"AI Agents Push Humans Out of the Loop"* — human cognitive requirements treated as *"governance add-ons that can be adapted into AI agent systems after they are developed."*
- **Design implication:** `01-anchor.md`, `03-frames/human-frames.md`, and `06-brief.md` remain human-authored; `06-brief.md` requires an explicit `## Outsource-to-Understanding Split` separating *Safe to Delegate* from *Human Judgment Required*.

### 8. Flow & Pseudo-Autonomy (Csikszentmihalyi, 1970s/1990; Csikszentmihalyi & Nakamura, 2002)
- Flow definition quoted in Part 2 (1990): *"a sense that one's skills are adequate to cope with the challenges at hand, in a goal-directed, rule-bound action system that provides clear clues as to how well one is performing."* Optimal state pairs **high challenge** with **high skill**.
- Over-helpful agents collapse challenge and control; presenting opaque, complex option lists creates **pseudo-autonomy** (pseudo-choices) rather than genuine control.

### 9. Design Fixation (Jansson & Smith, 1991)
- Designers asked to design an inexpensive, disposable, spill-proof coffee cup were either shown a flawed example (a straw/mouthpiece cup that leaks when tipped or squeezed) or given no example.
- Those shown the flawed example produced more designs with straws/mouthpieces that leaked, and were less flexible and original.
- Crucial takeaway: **even when a user rejects an AI's unsolicited "next steps," seeing them contaminates subsequent brainstorming.**
- **Design implication:** Ban prescriptive/next-step output in `cartographer` and `blind-framer`, and enforce the `human-frames.md` SHA-256 lock *before* `blind-framer` runs.

### 10. Direction of AI Development ("Tech Tree")
- **Helen Toner**, *"Unresolved debates about the future of AI"* — asks *"are we on a good branch of the tech tree?"* (noting the capability-reliability gap, lack of middle ground between broad pre-training and narrow context windows, and scaling costs).
- **Daron Acemoglu** (Part 1): *"While it is obvious that the current models are doing things that are misaligned with human objectives, one still must ask, which humans? Whose objectives?"*
- **Daron Acemoglu & Simon Johnson** (Part 2): *"Shared visions can just as easily trap us... once a shared vision locks in a specific direction, it becomes difficult for people to break out of its hold and explore different trajectories that might be socially more beneficial."*

---

## Provenance Note on Supplemental References
During initial workflow synthesis before this repository was built, three related academic identifiers were discussed that were **not** named verbatim in the fetched text of the two fast.ai posts:
- Attributing the molecular biology activator/inhibitor study specifically to Dunbar
- Attributing the Dutch Railways train litter-bin study analysis to Dorst & Cross (and a specific percentage of newspapers in litter)
- Citing Wiltschnig, Christensen & Ball (2013) with a specific percentage of reverse-direction co-evolution episodes

**Verification rule for contributors/agents:** Treat those specific author pairings and numerical percentages as **unverified secondary notes** until confirmed directly against primary PDFs. They are intentionally omitted from quantitative claims inside `discover/` code and prompts.

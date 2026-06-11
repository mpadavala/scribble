
# one-pager

Generate a professional sketchnote-style one-pager PDF on any topic.

## Usage

```
/one-pager <topic>
/one-pager <topic1> | <topic2> | <topic3>
```

## Instructions

### Multiple Topics (Parallel Mode)

If the input contains `|` (pipe) separators, split it into individual topics and spawn one Agent per topic **in a single message** so they run concurrently. Each agent should:
- Use a unique temp file: `/tmp/one-pager-content-<topic-slug>.json` (and `/tmp/one-pager-analysis-<topic-slug>.md`)
- Follow all the same steps below (Step 0 through Step 4)
- Generate its PDF independently

The agent prompt should include the full instructions from this file and the specific topic. After all agents complete, report which PDFs were generated and open them all.

### Single Topic

When this skill is invoked with a single topic, follow these steps:

### Step 0: Analyze the Topic for Teaching

Before writing any content, think through the topic's pedagogical structure. Work through the following questions and write your analysis to `/tmp/one-pager-analysis.md`. This analysis directly informs every section of the content JSON.

#### 0a. Topic Decomposition
- What are the 8-12 core sub-concepts within this topic?
- Which are foundational (must understand first) and which are advanced (build on others)?
- Draw the dependency graph: which concepts require which prerequisites?
- Rank them by importance: if you could only teach 6, which 6?

#### 0b. Teaching Strategy
- What is the single most common misconception about this topic? The one-pager must address it directly.
- What mental model or analogy makes the core mechanism click? (This becomes the memory hook.)
- What is the ideal learning order? (Foundation → mechanism → application → pitfalls → advanced) This determines the block order.
- What does someone ALREADY know when they come to this topic? Don't waste space re-explaining prerequisites.
- What is the ONE thing a reader should walk away understanding? Every section should reinforce this central insight.

#### 0c. Key Questions the One-Pager Must Answer
Generate 10 questions that a learner would ask, ordered from basic to advanced. These questions drive what goes into each section:

1. **"What is this?"** → First block (definition/core idea)
2. **"How does it work?"** → Second and third blocks (mechanism/internals)
3. **"What are the key components/types?"** → Keywords section
4. **"What does a typical workflow look like?"** → Flow section
5. **"What are the numbers that matter?"** → Stats and Facts sections
6. **"What mistakes do people make?"** → Tips section (expert warnings)
7. **"What's the quick reference I'd tape to my monitor?"** → Cheatsheet section
8. **"What's surprising or counterintuitive about this?"** → Highlights (Did You Know?)
9. **"Where did this come from / what's the history?"** → Sprinkle across Facts and Highlights
10. **"When should I use this vs alternatives?"** → Final block or tip

#### 0d. Content Depth Calibration
- **Technical topics** (algorithms, protocols, tools): Lead with "what problem does this solve?" not "what is this?" Include complexity bounds, real-world systems that use it, and failure modes.
- **Conceptual topics** (theories, frameworks, mental models): Lead with the core insight, then show how it applies across domains. Include common misapplications.
- **Practical topics** (tools, workflows, techniques): Lead with the outcome, then show the steps. Include "what to do when things go wrong" and real command/syntax.
- **Survey topics** (types of X, comparison of Y): Create a clear taxonomy. Each block should cover one category with its tradeoffs. The flow should be a decision process for choosing between them.

#### 0e. Section-to-Question Mapping
After generating the questions, explicitly assign each question to a section of the JSON. Every section must answer at least one question. If a section doesn't answer a real question, it's filler — replace it.

Write this analysis to `/tmp/one-pager-analysis-<topic-slug>.md`, then use it to drive the content in Step 1.

### Step 1: Generate Content JSON

Using your analysis from Step 0, create a JSON file at `/tmp/one-pager-content-<topic-slug>.json` with this exact structure. Every section should trace back to a question from 0c and reflect the teaching strategy from 0b:

```json
{
    "title": "Short Title (2-5 words)",
    "subtitle": "One-line tagline describing the topic",
    "blocks": [
        {"heading": "Section Name", "body": "2-3 concise sentences", "icon": "brain"},
        // Include exactly 6 blocks
        // Available icons: brain, gear, lightbulb, rocket, target, book, clock, warning, star, check, arrow_right
    ],
    "flow": {
        "title": "Process/Flow Name",
        "steps": ["Step 1", "Step 2", "Step 3", "Step 4", "Step 5"]
    },
    "facts": [
        // 6 interesting stats or facts with specific numbers where possible
    ],
    "keywords": [
        {"term": "Term", "definition": "Short definition"},
        // 7 key terms — this fills the left sidebar and must balance the right sidebar height
    ],
    "tips": [
        // 3 actionable best practices
    ],
    "cheatsheet": [
        // 4 quick-reference rules or formulas
    ],
    "memory_hook": "A memorable analogy or one-liner that captures the essence of the topic",
    "stats": [
        {"value": "123", "label": "Short label"},
        // Exactly 6 stat boxes
    ],
    "highlights": [
        // 6 "Did You Know?" items — this fills the right sidebar and must balance the left sidebar height
    ]
}
```

### Content Guidelines

**Overall philosophy:** Write like an expert teaching a smart friend — concise, specific, and genuinely useful. Every sentence must earn its place. Avoid filler, generic statements, and things anyone could guess. A great one-pager makes the reader say "I didn't know that" at least 3 times.

**Layout constraint (CRITICAL):** Use exactly 7 keywords and 6 highlights to avoid dead zones. The left sidebar (keywords) and right sidebar (facts + highlights) must be roughly equal in height.

**Length budget (CRITICAL for fitting one page):** The renderer targets A4 at 300 DPI. Content that is too verbose overflows the page. Follow these character limits strictly:
- **Block body:** Max 180 characters each (~2 short sentences). Be punchy, not exhaustive.
- **Keyword definitions:** Max 90 characters each — one clear sentence, no semicolons chaining two ideas.
- **Facts:** Max 100 characters each.
- **Highlights:** Max 100 characters each.
- **Tips:** Max 140 characters each.
- **Memory hook:** Max 150 characters.
- **Flow step labels:** Max 25 characters each.
If you can't fit the idea in the budget, sharpen the wording — don't exceed the limit.

#### Blocks (6 required)
- Tell a **coherent story** — order them as a logical progression (foundations → core concepts → advanced/nuances), not a random grab bag
- Each block should cover a **distinct** aspect — zero overlap between blocks
- Body text: lead with the most important insight, then support it. No "This is important because..." preamble
- Pick icons that genuinely match the concept, not just to vary them

#### Facts (6 required)
- Every fact must include a **specific number, date, or measurement** — "studies show" is banned
- Prioritize **surprising or counterintuitive** facts over well-known ones
- Attribute claims to sources when possible (e.g., "MIT 2023 study found...")
- Mix scales: include both macro stats (industry-wide) and micro stats (per-unit/per-person)

#### Keywords (exactly 7)
- Choose the **non-obvious essential** terms — skip anything a beginner would already know
- Definitions should add real insight, not just rephrase the term name. Bad: "Variance — a measure of variance." Good: "Variance — how far values spread from the mean; squaring prevents negatives from canceling out"
- Include at least 1-2 terms that distinguish a practitioner from a novice

#### Tips (3 required)
- Write **expert-level** advice — the kind of thing you learn after making mistakes, not from reading page 1 of a textbook
- Each tip should be immediately actionable, with a clear "do this" or "avoid that"
- Include the **why** — what goes wrong if you ignore the tip
- Bad: "Always test your code." Good: "Run tests on a separate dataset from training — accuracy on training data is meaningless for real-world performance"

#### Cheatsheet (4 required)
- Include formulas, commands, or patterns that someone would **actually look up** during work
- Use proper notation — don't simplify to the point of being wrong
- These should be reference-worthy, not introductory

#### Stats (exactly 6)
- Values should be **punchy and memorable** — round to impactful numbers (e.g., "10x" not "9.7x")
- Labels must be ultra-short (2-4 words max)
- Together, the 6 stats should paint a quantitative picture of the topic's scale and impact

#### Highlights / Did You Know? (exactly 6)
- These are the **"wow factor"** items — historical origins, surprising connections, counterintuitive truths
- Each should be a self-contained interesting nugget someone would share at dinner
- Avoid repeating anything from the Facts section — these are complementary, not redundant

#### Flow (5 steps)
- Capture the **core workflow, lifecycle, or decision process** central to the topic
- Steps should be concrete actions or stages, not vague phases
- Someone following these 5 steps should be able to actually do the thing

#### Memory Hook
- Must be a **genuinely clever analogy** that maps the topic's core mechanism to something visceral and familiar
- Avoid clichéd metaphors (journey, building blocks, puzzle pieces, Swiss Army knife)
- Test: would someone actually repeat this to explain the concept to a friend?

#### Writing Quality
- Active voice, present tense
- Concrete beats abstract — prefer examples over definitions
- No weasel words (generally, typically, various, etc.) unless qualifying real uncertainty
- Every adjective and adverb must add information — cut "very", "really", "extremely"

### Step 2: Generate the PDF

Run the generator:

```bash
python generate.py "<topic>" --json-input /tmp/one-pager-content-<topic-slug>.json -o <topic-slug>.pdf
```

Where `<topic-slug>` is the topic in lowercase with spaces replaced by hyphens, truncated to 50 characters.

### Step 3: Open the PDF

```bash
open output/onepager/<topic-slug>.pdf
```

### Step 4: Verify

Read the generated PDF to visually verify there are no dead zones or layout issues. If there are imbalanced sections, adjust the JSON content (add/remove items) and regenerate.
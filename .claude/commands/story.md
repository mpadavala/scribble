# story

Generate a 2-minute interview-ready narrative on any topic — structured as if you're explaining it to an interviewer with real-life examples, key insights, and stats.

## Usage

```
/story <topic>
/story <topic1> | <topic2> | <topic3>
```

## Instructions

### Multiple Topics (Parallel Mode)

If the input contains `|` (pipe) separators, split it into individual topics and spawn one Agent per topic **in a single message** so they run concurrently. Each agent should:
- Use a unique temp file: `/tmp/story-content-<topic-slug>.json`
- Follow all the same steps below (Step 1 through Step 3)
- Generate its PDF independently

The agent prompt should include the full instructions from this file and the specific topic. After all agents complete, report which PDFs were generated and open them all.

### Single Topic

When this skill is invoked with a single topic, follow these steps:

### Step 1: Generate the Story Content

Create a JSON file at `/tmp/story-content-<topic-slug>.json` with this exact structure. Write it as a compelling 2-minute spoken narrative — the kind that makes an interviewer lean forward and say "tell me more."

```json
{
    "title": "Topic Title",
    "subtitle": "One-line hook that frames why this matters",
    "opener": "2-3 sentences that grab attention immediately. Start with a surprising stat, a real-world failure/success, or a counterintuitive statement. This is your first impression — make it count. Never start with 'So...' or a dictionary definition.",
    "context": "2-3 sentences setting the stage — what problem exists, why it matters now, what's at stake. Ground it in real numbers and real companies.",
    "core_explanation": "4-5 sentences explaining the core concept clearly and concisely. Use an analogy or mental model. Explain it like you truly understand it, not like you memorized a textbook. This is the 'here's how it actually works' section.",
    "real_examples": [
        {"company_or_case": "Real company or case study name", "what_happened": "2-3 sentences describing what they did, what the result was, and why it matters. Include specific numbers."},
        {"company_or_case": "Second example", "what_happened": "2-3 sentences. Choose a contrasting example — different scale, different industry, or a failure vs success."},
        {"company_or_case": "Third example", "what_happened": "1-2 sentences. A brief third example for breadth."}
    ],
    "key_insights": [
        "Insight 1 — a non-obvious truth about the topic that shows depth of understanding",
        "Insight 2 — a practical lesson learned from real-world application",
        "Insight 3 — a forward-looking insight about where this is heading",
        "Insight 4 — a common misconception corrected with evidence"
    ],
    "stats": [
        {"value": "Specific number or metric", "context": "What it measures and why it's significant"},
        {"value": "Second stat", "context": "Brief explanation"},
        {"value": "Third stat", "context": "Brief explanation"},
        {"value": "Fourth stat", "context": "Brief explanation"},
        {"value": "Fifth stat", "context": "Brief explanation"}
    ],
    "closer": "2-3 sentences that tie it all together. End with a forward-looking statement or a strong conclusion that an interviewer would remember. Leave them thinking 'this person really gets it.'"
}
```

### Content Guidelines

**Tone:** Confident, conversational, and authoritative — like a senior engineer or product leader explaining something they've worked on deeply. Not academic, not casual-sloppy. The sweet spot between expertise and accessibility.

**Timing:** The full narrative (opener + context + core_explanation + examples + closer) should be speakable in ~2 minutes at a natural pace (~300 words total for the narrative sections). Don't pack in too much — an interviewer values clarity and depth over breadth.

**Real examples are mandatory:**
- Use REAL companies, REAL incidents, REAL data — never hypothetical scenarios
- Include specific numbers (revenue impact, scale, timeline)
- At least one example should be well-known (signals awareness) and one should be non-obvious (signals depth)

**Stats must be specific and sourced:**
- Every stat needs a real number — "significant increase" is banned
- Include year or source where possible (e.g., "Gartner 2024", "AWS re:Invent 2023")
- Mix macro (industry-level) and micro (per-unit/per-team) metrics

**Key insights should demonstrate mastery:**
- These aren't facts — they're interpretations that show you've synthesized information
- Each should pass the "would an interviewer be impressed?" test
- Avoid generic advice — be specific to this topic

**The closer must land:**
- Connect back to the opener (full circle)
- Show you understand where the industry is going
- Leave a memorable final thought — the sentence they'll recall 5 minutes later

### Step 2: Generate the PDF

Run the generator:

```bash
python generate_story.py "<topic>" --json-input /tmp/story-content-<topic-slug>.json -o <topic-slug>-story.pdf
```

Where `<topic-slug>` is the topic in lowercase with spaces replaced by hyphens, truncated to 50 characters.

### Step 3: Open the PDF

```bash
open output/story/<topic-slug>-story.pdf
```

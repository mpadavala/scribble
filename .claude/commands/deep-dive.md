# deep-dive

Generate a comprehensive topic summary optimized for rapid mastery and deep understanding.

## Usage

```
/deep-dive <topic>
/deep-dive <topic1> | <topic2> | <topic3>
```

## Instructions

### Multiple Topics (Parallel Mode)

If the input contains `|` (pipe) separators, split it into individual topics and spawn one Agent per topic **in a single message** so they run concurrently. Each agent should:
- Use a unique temp file: `/tmp/deep-dive-content-<topic-slug>.json`
- Follow all the same steps below (Step 1 through Step 3)
- Generate its PDF independently

The agent prompt should include the full instructions from this file and the specific topic. After all agents complete, report which PDFs were generated and open them all.

### Single Topic

When this skill is invoked with a single topic, follow these steps:

### Step 1: Generate the Deep-Dive Content

Create a JSON file at `/tmp/deep-dive-content-<topic-slug>.json` with this exact structure. Fill it with thorough, accurate, expert-level content:

```json
{
    "title": "Topic Title",
    "subtitle": "One-line essence of the topic",
    "what_is_it": "2-3 sentence crystal-clear definition. No fluff — explain what it IS, what problem it solves, and where it sits in the broader landscape.",
    "core_concepts": [
        {"concept": "Concept Name", "explanation": "2-3 sentences explaining the concept at depth. Include WHY it matters, not just WHAT it is."},
        // 6-8 core concepts, ordered from foundational to advanced
    ],
    "how_it_works": [
        "Step-by-step explanation of the internal mechanism",
        // 5-7 steps that trace the flow from input to output
    ],
    "tradeoffs": [
        {"choice": "X vs Y", "when_x": "Use X when...", "when_y": "Use Y when..."},
        // 4-5 key tradeoffs or comparisons
    ],
    "scenarios": [
        {"scenario": "Scenario description", "approach": "How to handle it and why"},
        // 5-6 common real-world scenarios with solutions
    ],
    "quick_fire": [
        {"q": "Concise question?", "a": "Precise answer in 1-2 sentences."},
        // 10-12 rapid Q&A pairs covering breadth and depth
    ],
    "gotchas": [
        "Common mistake or misconception with explanation of why it's wrong",
        // 5-6 pitfalls, edge cases, and things that trip people up
    ],
    "comparisons": [
        {"item": "Related Technology/Concept", "difference": "How it differs from the main topic in one sentence"},
        // 4-5 comparisons with related or commonly confused concepts
    ],
    "one_liners": [
        {"term": "Sub-topic", "summary": "One-sentence expert summary"},
        // 8-10 rapid-fire one-line summaries of key sub-topics
    ],
    "resources": [
        "Seminal paper, book, or reference with year — e.g., 'Designing Data-Intensive Applications (Kleppmann, 2017)'",
        // 3-4 essential resources
    ]
}
```

### Content Guidelines

- **Depth over breadth** — this is for someone who needs to truly understand the topic, not just recognize terms
- **Explain the WHY** — for every concept, include why it exists, what problem it solves, and what goes wrong without it
- **Be specific** — use real numbers, real systems, real examples. "Database X uses this" beats "some databases use this"
- **Cover edge cases** — the gotchas section should include things that only come up in practice or under pressure
- **Quick-fire Q&A** — these should range from basic ("What is X?") to advanced ("What happens when X fails during Y?")
- **Tradeoffs must be balanced** — show genuine pros/cons for both sides, not a strawman comparison
- **Scenarios should be realistic** — "You have 10M users and need to..." not "Imagine a hypothetical..."

### Step 2: Generate the PDF

Run the generator:

```bash
python generate_deepdive.py "<topic>" --json-input /tmp/deep-dive-content-<topic-slug>.json -o <topic-slug>-deepdive.pdf
```

Where `<topic-slug>` is the topic in lowercase with spaces replaced by hyphens, truncated to 50 characters.

### Step 3: Open the PDF

```bash
open output/deepdive/<topic-slug>-deepdive.pdf
```

# Scribble

Sketchnote-style PDF documents on any topic, generated with the Claude API.

Scribble is a small toolkit of Python CLIs that turn a topic into a polished, visually rich PDF — the kind you'd hand to a teammate to get them up to speed in under five minutes. Three formats, one aesthetic.

## Formats

| Format | Script | What it produces |
| --- | --- | --- |
| **one-pager** | `generate.py` | Dense single-page visual summary with 15+ content areas |
| **story** | `generate_story.py` | 2-minute interview-ready narrative with examples and stats |
| **deep-dive** | `generate_deepdive.py` | Long-form, multi-page structured exploration |

## Quick start

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...

python generate.py "Vector databases"
python generate_story.py "Claude Skills"
python generate_deepdive.py "Cap tables for early-stage startups"
```

Output lands in `output/<format>/<topic-slug>.pdf`.

## Customizing the style

Drop `.txt`, `.md`, or `.json` files into `samples/`. They're injected into the prompt as style references — Claude will mimic the tone, structure, and voice of the samples you provide. Leave the directory empty to use the default sketchnote style.

## Options

```bash
python generate.py "Your Topic" -o custom-name.pdf
```

## Requirements

- Python 3.10+
- `ANTHROPIC_API_KEY` environment variable
- macOS (current font stack uses MarkerFelt / Chalkboard)

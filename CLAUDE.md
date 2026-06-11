# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

**Scribble** is a Python toolkit that generates sketchnote-style PDF documents on any topic using the Claude API. It produces three document formats:

- **one-pager** (`generate.py`) — dense single-page visual summary with 15+ areas
- **story** (`generate_story.py`) — 2-minute interview-ready narrative
- **deep-dive** (`generate_deepdive.py`) — long-form structured exploration

Users can drop sample files into `samples/` to influence the style and tone of generated output.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Generate a one-pager
python generate.py "Your Topic Here"

# Generate a story
python generate_story.py "Your Topic Here"

# Generate a deep-dive
python generate_deepdive.py "Your Topic Here"

# Custom output filename (any generator)
python generate.py "Your Topic Here" -o custom-name.pdf
```

## Required Environment

- `ANTHROPIC_API_KEY` must be set

## Architecture

- `generate.py`, `generate_story.py`, `generate_deepdive.py` — single-file CLIs per format. Three stages: load samples → call Claude API for structured JSON content → render PDF with Pillow (sketchnote style).
- `samples/` — drop `.txt`, `.md`, or `.json` files here. They are injected into the Claude prompt as style references. If empty, the tool uses default professional style.
- `output/` — generated PDFs land here under per-format subdirectories (`output/onepager/`, `output/story/`, etc.), named by topic slug or `-o` flag.

## Key Design Decisions

- Claude returns content as a JSON object (`title`, `subtitle`, `sections[]`), not freeform text. This keeps PDF rendering deterministic.
- The model used for generation is `claude-sonnet-4-6` (configured in `generate_content()`).
- PDF layout uses MarkerFelt/Chalkboard fonts with a warm sketchnote color scheme (`render` function).

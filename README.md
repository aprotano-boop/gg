# AI Research Tool

A dependency-light Python CLI for stock research, marketing research, and social media research. It can collect open research evidence from:

- **Google Custom Search JSON API** for web results
- **YouTube Data API v3** for video/content signals
- **Reddit API** for community discussion signals
- **OpenAI Responses API** for AI synthesis when an API key is available

If an API key is missing, the tool skips that source and adds a warning instead of failing the whole run. If `OPENAI_API_KEY` is not set, it uses a local heuristic brief so you can still test the workflow for free.

## Install

```bash
python -m pip install -e .
```

## Configure API keys

Copy the example environment file and fill in the keys you have:

```bash
cp .env.example .env
```

Then export the variables in your shell or use your preferred dotenv loader.

### Google Custom Search

Required variables:

- `GOOGLE_API_KEY`
- `GOOGLE_CSE_ID`

The tool calls the Custom Search JSON API `cse.list` endpoint.

### YouTube

Required variable:

- `YOUTUBE_API_KEY`

The tool calls YouTube Data API v3 `search.list` with `part=snippet` and `type=video`.

### Reddit

Required variables:

- `REDDIT_CLIENT_ID`
- `REDDIT_CLIENT_SECRET`
- `REDDIT_USER_AGENT`

The tool uses Reddit OAuth client credentials to search public Reddit posts. Use a descriptive `REDDIT_USER_AGENT` that identifies your app and Reddit username.

### OpenAI

Required variable for AI synthesis:

- `OPENAI_API_KEY`

Optional variable:

- `OPENAI_MODEL` (defaults to `gpt-4.1-mini`)

Without `OPENAI_API_KEY`, the tool still produces a local non-AI heuristic analysis.

## Usage

### Marketing research

```bash
ai-research "AI note taking apps for sales teams" --mode marketing --per-source 5
```

### Stock research

```bash
ai-research "NVDA stock AI datacenter demand" --mode stock --format markdown --output reports/nvda.md
```

### Social media research

```bash
ai-research "best budget espresso machine" --mode social --format json --output reports/espresso.json
```

## Output

Reports include:

1. warnings for skipped API sources or failed calls,
2. an executive analysis section,
3. evidence-backed findings,
4. opportunities,
5. risks and caveats,
6. recommended next research steps, and
7. the raw evidence list with URLs and source metrics where available.

## Notes and limitations

- This is an open-source research assistant, not financial, legal, medical, or compliance advice.
- API quotas, pricing, and access rules are controlled by Google, Reddit, and OpenAI.
- Search APIs return samples and may miss important sources; verify critical claims manually.
- Do not commit `.env` files or API keys.

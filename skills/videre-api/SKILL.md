---
name: videre-api
description: Use the Videre public API or MCP server for NFL fantasy projections, rankings, waivers, player comparisons and season totals. Use when an answer needs current projection floors and ceilings, or a player's outlook. Projections are floor, projection and ceiling, never bare point estimates.
---

# Videre API

Videre publishes NFL fantasy projections as a floor, a projection and a ceiling
for every player, plus rest-of-season rankings. The data is public,
read-only and needs no authentication.

## Preferred access: MCP tools

The MCP server at `https://videresports.com/api/mcp` (streamable HTTP,
stateless) exposes typed tools: `get_meta`, `get_projections`,
`get_season_totals`, `get_movers`, `get_waiver_wire`, `compare_players`,
`get_player`, `get_player_deltas`, `get_similar_players`,
`get_trade_probability` (sampled win probability for a two-sided trade),
`optimize_lineup` (exact best assignment of players to slots) and
`search_players` (resolve a name fragment to the player ids the other
tools take). Its server card is
at `https://videresports.com/.well-known/mcp/server-card.json`. One
markdown resource template is also exposed: `videre://players/{player_id}`
renders a single player's weekly projections as markdown with the source stamp
and the canonical player page link — use it for a one-player deep dive
worth quoting verbatim.

## REST access

Base URL: `https://videresports.com/api`. Full endpoint list:
`https://videresports.com/api-docs.html`; machine-readable description:
`https://videresports.com/.well-known/openapi.json`; API catalog (RFC 9727):
`https://videresports.com/.well-known/api-catalog`.

Key endpoints:

- `GET /api/meta` — available seasons/weeks, scoring formats, and the
  source stamp of the loaded forecast run. Call this first to learn what is
  current.
- `GET /api/projections` and `GET /api/artifact?season=2026&week=3` —
  projection rows. `week` is optional on `/artifact` (omit for the season).
- `GET /api/season` — season totals board.
- `GET /api/movers?season=2026&week=3` — largest projection changes.
- `GET /api/waiver` — waiver wire recommendations.
- `GET /api/compare` — head-to-head player comparison.
- `GET /api/players/{player_id}?season=2026` — one player's weekly rows.
  Player ids look like `00-0031234`; resolve a name with `search_players`
  (or `get_projections` filtered by position or team).

## Rules for using the numbers

- Projections are quantiles (q10, q25, q50, q75, q90) with tiers. Never
  collapse them to a single point estimate or rank on the median alone
  without saying so.
- Every numbers-bearing response carries its source stamp (for example
  `database_published_at` and `source_as_of`). Cite that stamp when
  an answer depends on freshness, and re-check `/api/meta` rather than
  assuming the current week.
- Rate-limit refusals name the retry delay (1 second for reads, 2 seconds
  for heavy tools; REST sends `Retry-After`). Wait that long once and
  retry; do not hammer.
- Data is republished weekly around games; last week's rows are history,
  not a preview of this week.
- `POST /api/ask` is the website's streaming question-answering form,
  rate-limited per caller. Prefer the data endpoints above for numbers;
  do not use Ask as a scraping path.

## Common questions

- Start/sit: `get_projections` for the week, filtered by position or team.
- Waivers: `get_waiver_wire` for pickup candidates.
- Trades: `get_trade_probability` with both sides' player ids.
- Lineups: `optimize_lineup` with players and slots.
- Player outlook: `get_player`, `get_player_deltas`, `get_similar_players`.
- Rankings: `get_season_totals`, and `/api/ros` for rest of season.

## Example

```bash
curl https://videresports.com/api/meta
curl "https://videresports.com/api/movers?season=2026&week=3&limit=8"
```

# Chat architecture

How a question in the chat panel becomes an answer. Specs: `.kiro/specs/chat` and
`.kiro/specs/knowledge-and-agent`. Status: rule-based chat built; language-model
agent not built (needs approval).

## Request flow

```mermaid
sequenceDiagram
  actor U as User
  participant P as chatPanel.js
  participant R as routes/chat.py
  participant I as rules.py + entities.py
  participant S as responder.py
  participant Q as query_engine (15 tools)
  participant D as data_access.py
  participant M as executeMapCommand

  U->>P: "IMMA gaps in Australia over 90% unprotected"
  P->>R: POST /api/chat {message, filters}
  R->>R: 422 if empty or over 500 characters
  R->>I: answer(message, filters)
  I->>S: Intent query_gaps + parameters
  S->>Q: call("filter_gaps", args)
  Q->>D: load gap file (cached)
  D-->>Q: rows, or DataNotBuilt
  Q-->>S: envelope {ok, data, source, error, flags}
  S-->>R: reply, table, offer, commands, week, tools, imma_derived
  R->>R: drop commands whose action is not allowed
  R-->>P: ChatResponse
  P->>P: render reply and table with textContent
  P->>M: run commands (filter and map intents)
  U->>P: click "Show on map" (gap queries)
  P->>M: run the offered commands
```

## Layers

```mermaid
flowchart TB
  subgraph Browser
    CP[chatPanel.js<br/>log, table, offer button]
    EX[window.executeMapCommand<br/>commands.js]
  end
  subgraph Server
    RT[routes/chat.py<br/>validate, allow-list]
    AN[chat.answer<br/>sanitise filters]
    RU[rules.interpret<br/>message to Intent]
    EN[entities.py<br/>countries, datasets, conditions]
    RS[responder.respond<br/>Intent to tools to wording]
    QE[query_engine.call<br/>registry, validator, envelope]
    DA[data_access.py<br/>only reader of data/processed]
  end
  ON[(ontology.json<br/>one vocabulary)]
  CF[(chat.json<br/>aliases, comparators, examples)]
  DATA[(country_stats.json<br/>gaps and release parquet)]

  CP -->|message + filters| RT --> AN --> RU
  RU --> EN
  EN --> ON
  EN --> CF
  RU --> RS --> QE --> DA --> DATA
  QE -.tool enums.-> ON
  RS -->|reply, table, offer, commands| RT --> CP
  CP -->|commands| EX
```

## The 15 tools

| Kind | Tools |
|---|---|
| Statistics | `country_summary`, `compare_countries`, `filter_countries`, `rank_countries`, `category_summary` |
| Gaps and regions | `gap_summary`, `filter_gaps`, `list_regions` |
| Map (return commands, never touch the map) | `map_select_country`, `map_zoom_to`, `map_zoom_by`, `map_pan`, `map_set_filters`, `map_set_gap_mode`, `map_clear` |

Every call returns the envelope `{ok, data, source, error, flags, elapsed_ms}`.
`call()` never raises. Error codes: `not_built`, `invalid_input`, `not_found`,
`ambiguous`, `kb_unavailable`, `internal`. Gap results carry
`flags.imma_derived = true`.

## Intents (first match wins, in this order)

`help`, `clear_filters`, `zoom_world`, `zoom_by`, `pan`, `show_gaps`, `query_gaps`,
`gap_summary`, `query_countries`, `rank_countries`, `compare`, `list_regions`,
`filter_datasets`, `filter_category`, `filter_name`, `select_country`,
`zoom_country`, `country_summary`, `category_summary`, `unknown`.

## Rules the design keeps

- A reply states only figures a tool computed. Every reply with figures ends with the
  data week and "indicative only".
- Messages are never run as code or as a query; they are matched against word lists.
- The server is read-only. Only allowed map actions are returned; the browser
  validates them again.
- The panel writes text with `textContent` only and changes the map only through
  `executeMapCommand`.
- When statistics are not built, the reply says so; filter and map commands still work.

## Where a language model would plug in

```mermaid
flowchart LR
  M[message + filters] --> RI[Rule_Interpreter<br/>built]
  M --> MI[Model_Interpreter<br/>not built, needs approval]
  RI --> X[Interpretation: Intent + parameters]
  MI --> X
  X --> RS[responder + Query_Engine<br/>unchanged]
```

The model, if added, only picks an Intent and parameters (or calls the same tools
through a Bedrock agent or MCP). Figures still come from the Query_Engine, and the
rules answer when the model is unavailable.

## Not built

- No language model, knowledge base or agent (open decision A; needs approval for
  AWS and any new dependency).
- No conversation memory: each message uses the message plus the current filters.
- Pressure figures wait for Global Fishing Watch data (week 6).

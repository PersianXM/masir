# Plan: <project name>

Read this when: you start, continue or are asked about any <project> work ("where are we?").
Last updated: <YYYY-MM-DD>

**Goal (fixed):** <one sentence>

## Rules of this file
- The goal and the existing steps are changed or removed only by the owner's decision.
- New work found on the way: if the goal needs it, it becomes a new step under the step it came from ends with "(new step, date)", and the owner is told before it starts; if not, it stays out of this plan (changelog).
- Marks: `[x]` done and checked · `[~]` in progress · `[ ]` not started · `[?]` waiting for the owner's decision · `[!]` waiting for the owner's action (outside the program).
- `[?]` items start with "Your decision: …" and `[!]` items with "Your action: …"; after " — " comes the reason or a short fact.
- Every ticked item names its evidence in brackets (version, commit or date).

## Where we are
<one short plain sentence, no code names: for example "Waiting for two decisions from you in step 3">
- <details, only if needed, in a few short lines>

## Tree

```mermaid
flowchart LR
  G["Goal: ..."]
  G --> M1["1. ... ✓"]
  G --> M2["2. ... ◐"]
  G --> M3["3. ... ○"]
  classDef done fill:#ECEFE4,stroke:#6B7F4E,color:#3F4C2C
  classDef doing fill:#F8EADC,stroke:#C27C3E,color:#6E4119
  classDef wait fill:#F6E2DF,stroke:#B5453A,color:#74261E
  classDef todo fill:#F0EEE6,stroke:#87867F,color:#444441
  class M1 done
  class M2 doing
  class G,M3 todo
```

## Main plan

- [ ] **1. <main step>**
  - [ ] 1.1 <sub-step> (<source>)
- [ ] **2. <main step>**
  - [ ] 2.1 <sub-step>
  - [ ] 2.2 <work that turned out to be needed> (new step from 2.1, <YYYY-MM-DD>)

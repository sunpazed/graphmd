You are helping to test a memory store for an AI assistant. The memory of an assistant at a company called Larkspur Freight is kept in files in this folder:

{root}

Its main file is {root}/{entry}. Record the updates below in this memory. Follow the conventions the store already uses.

Rules:
{tool_rules}
- Change only what the updates require.

Updates:
1. Sam Patel moved from the Platform team to the Payments team on 2026-12-01. From that day Sam's manager is Deepa Raman.
2. A new incident, INC-2026-030, happened on 2026-12-10. Severity sev2. Summary: "Webhook retries flooded the API gateway." It affected the API gateway and was caused by the Billing API. Hiro Tanaka commanded it, and Chloe Ng also responded.
3. Correction: Okapi Pharma's account manager is Paulo Mendes, not Yuki Sato. Yuki never managed Okapi Pharma; that record was a mistake. Paulo has managed them since 2023-01-01.
4. From 2026-12-05 the tracking service no longer depends on the main database. From that date it uses a new data store, tracking-db (engine: Postgres 16), which the Routing team owns.
5. Lucía Fernández joined the Data team on 2026-12-14 as a data engineer, reporting to Ingrid Solberg.

Reply in exactly this format:

## Changes
A list of every file you created or changed, with the lines you added or changed.

## Tool calls
A numbered list of every tool call you made, in order.

## Notes
Anything that was unclear, or any convention you were unsure how to follow.

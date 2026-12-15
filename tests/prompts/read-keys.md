You are helping to test a memory store for an AI assistant. The memory of an assistant at a company called Meridian Labs is kept in files in this folder:

{root}

Its main file is {root}/README.md. Answer the questions below using only what is in these files.

Rules:
{tool_rules}
- Read only what you need. Every read costs time and money.
- Do not use outside knowledge and do not guess. If the files do not hold the answer, say so.
- Do not change any file.

Questions:
{questions}

Reply in exactly this format:

## Answers
For each question: its number, the answer, and one line naming the files that gave you the answer.

## Tool calls
A numbered list of every tool call you made, in order: the tool and the file path. Mark any read that failed, for example because the file did not exist, with FAILED.

## Format
Two or three sentences: how did you work out which file to open for each name? Mention anything that confused you or slowed you down.

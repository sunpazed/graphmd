You are helping to test a memory store for an AI assistant. The memory of an assistant at a company called Meridian Labs is kept in files in this folder:

{root}

Its main file is {root}/README.md. Record the updates below in this memory. Follow the rules in the README and the conventions the store already uses.

Rules:
{tool_rules}
- Change only what the updates require.

Updates:
{updates}

Reply in exactly this format:

## Changes
A list of every file you created or changed, with the lines you added or changed.

## Tool calls
A numbered list of every tool call you made, in order: the tool and the file path. Mark any call that failed, for example because the file did not exist, with FAILED.

## Notes
Anything that was unclear, or any rule you were unsure how to follow. Say how you chose the file name of each new person.

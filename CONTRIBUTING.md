# Contributing

Thanks for helping with Starfen. It's early, so for anything large, open an issue first and say what you have in mind.

## Start

1. Members branch in the repository. Everyone else forks it.
2. Branch from the latest `main` as `<type>/<topic>`, such as `fix/reconnect`.
3. Read the repository's `AGENTS.md`. It names the checks to run, and CI runs the same ones.

## Pull requests

- One change per pull request. Open unfinished work as a draft.
- Title it the [Conventional Commits](https://www.conventionalcommits.org) way, such as `fix(server): resume the stream after a reconnect`. A check on each pull request tells you if it doesn't.
- In the description, say what changed and why, how you checked it, and what you didn't check.
- Pull requests are squash-merged, so the title and the description become the commit on `main`. Write them for whoever reads the history.
- If an AI agent helped, end your commits with its `Co-Authored-By:` line, and leave it out of the description. GitHub carries it into the squash commit.
- A maintainer reviews and merges.

## Issues

Search first, and add to an issue that's already there. One bug or idea per issue. For a bug, say how to make it happen, what you expected, and your version and OS.

Never put a vulnerability in an issue. See [SECURITY.md](SECURITY.md).

## AI agents

Agents follow the same rules. Each repository's `AGENTS.md` and the shared [skills](https://github.com/starfen-labs/skills) tell them how.

## License

What you contribute is under the repository's license, MIT.

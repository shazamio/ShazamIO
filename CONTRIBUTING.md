# Contributing

## Setup

You need [`uv`](https://docs.astral.sh/uv/) and [`just`](https://just.systems/)
on `PATH`.

```sh
just install
```

`just --list` prints every recipe with what it does.

## Before opening a pull request

```sh
just ci
```

That is what the workflows gate on. `just format` applies what the linter can
fix by itself.

Committing runs some of the same recipes as git hooks; `.pre-commit-config.yaml`
lists which. Every pull request runs the suite on each supported interpreter.

## Tests that call Shazam

`just test` never reaches the network. A test that calls Shazam or Apple is
marked `@pytest.mark.vcr` and replays the answers recorded for it, one cassette
per test under `tests/cassettes/<module>/<test>.yaml`, or
`<Class>.<test>.yaml` for a test inside a class. Any other test that
tries to connect fails with `RuntimeError: Network is disabled`; only
`127.0.0.1` is allowed, for the local test server.

Adding a test that calls a real service:

1. Mark it `@pytest.mark.vcr`.
2. Run `just test-update`. It records the cassettes that are missing and leaves
   the existing ones alone; pass a path or `-k` to narrow it down.
3. Run `just test` offline, then commit the cassette with the test.

`just test-rerecord` replaces every cassette with what the services answer
today. Use it when an answer changed on purpose, then review the diff.

Assert on the shape of an answer, not on values Shazam is free to change: a
track key is digits, a chart has entries. A re-recorded cassette then keeps
passing as long as the library still parses what comes back.

What a cassette keeps is decided in `tests/conftest.py`, and every rule there
says why:

- Request headers are dropped, so nothing a request carries is committed.
- Response headers are kept only where the library reads them
  (`Content-Type`, `Location`, `Retry-After`). The rest are CDN details that change on every
  recording, and some name the edge nearest to whoever recorded.
- HTML bodies are emptied; the library reads only their status and headers.
- `429` responses are left out, so replay does not sleep through retries.
- The recognize URL carries two random uuids, so requests match with them
  masked.

Check a new cassette for anything personal before committing it.

The `cassettes` workflow runs `just test-rerecord` every Monday and commits
nothing. Green means the library still parses what the services answer today.
Red means Shazam changed something. A red run uploads the re-recorded cassettes
as the `cassettes` artifact: read the failing test's cassette there first, since
the services may answer differently by the time you re-record locally. Then fix
the library, re-record, and commit both.

## When a method returns nothing

Shazam's API is undocumented and moves without notice. `just probe` runs every
public `Shazam` method against the live service, one request at a time, prints
a status line for each answer and the start of the last one, and marks each call
that does not answer as expected. Paste its output into the issue.

## Dependency constraints

Do not add or raise a bound by guessing. `pyproject.toml` documents what its
constraints mean, and `just test-floor` measures them.

## Documentation

The site at https://shazamio.github.io/ShazamIO/ is built from `docs/` by
[Zensical](https://zensical.org/), and its API reference from the docstrings
under `src/`. `just docs-serve` previews it and `just docs-build` builds it,
failing on a link to a page or an anchor that does not exist. The pages include
`README.md`, `MIGRATION.md`, `CHANGELOG.md` and this file, so a link in them
points at a full URL rather than at another Markdown file.

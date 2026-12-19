# ox-zero-tui
A terminal analysis board for OXOX: play out a game and watch the [ox-zero](https://github.com/VladislavKorecky/ox-zero) engine think about every position, live.

![ox-zero-tui analysing a position: X can win at 4,6 or 5,7, and the engine has found both](docs/screenshot.svg)

## Why
ox-zero is an engine that learns OXOX through self-play, and it is only a command-line program: it answers one question about a position and exits. That is the right shape for an engine, but a poor way to look at one. This app is the window into it:

- **See what the engine thinks.** As in chess analysis software, the engine analyses whatever position is shown, all the time: its evaluation, its favourite moves, the line it expects. Step back through a game and the analysis follows.
- **Play against it.** Hide its thoughts, make your move, and let it answer with its best move.
- **Compare engines.** An ox-zero build ships several named engines. Switch between them on the same position to see how they differ.
- **Keep the engine honest.** The app talks to ox-zero only through its command-line protocol, so it is that protocol's first real user: anything awkward here is a protocol problem, fixed in the engine.

The rules come from [oxox-lib](https://github.com/VladislavKorecky/oxox-lib), not the engine, so the board stays playable even without an engine.

## Quick start
You need [uv](https://docs.astral.sh/uv/) and ox-zero 1.0.0 or later on your `PATH`.

```
uv tool install git+https://github.com/VladislavKorecky/ox-zero-tui
ox-zero-tui
```

Click a cell to play there, `Space` plays the engine's best move, `←`/`→` step through the game, `h` hides the analysis and `n` starts a new game. The engine picker at the top right switches engines. All controls are in the [design](docs/design.md#controls).

## Docs
- [Design](docs/design.md): the boundary with the engine and the rules, how it starts, the state it holds, how it runs engine processes, its layout and controls.
- [Development](docs/development.md): setting up the repository, running tests (with the mock engine or a real one) and lint, CI.

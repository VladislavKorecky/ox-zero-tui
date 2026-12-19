# Design

A terminal interface to the ox-zero engine, built with [Textual](https://textual.textualize.io): an open analysis board, as in chess analysis software. The engine analyses whatever position is shown, all the time, and shows what it is thinking. Playing against it means hiding its thoughts and letting it pick its moves.

## Boundary

The TUI is a frontend on top of two independent pieces:

- **The rules come from [oxox](https://github.com/VladislavKorecky/oxox-lib).** It decides legality, whose turn it is and how a game ends, at once and without the engine. A missing or broken engine leaves the board playable.
- **The analysis comes from ox-zero,** which the TUI runs only through `ox-zero` commands, reading their JSON answers (see its [CLI](https://github.com/VladislavKorecky/ox-zero/blob/main/docs/design/cli.md)). It never imports ox-zero, so any build that speaks the protocol works, including an older release or a local checkout.

```
uv tool install git+https://github.com/VladislavKorecky/ox-zero-tui
ox-zero-tui
```

## Starting it

`ox-zero-tui` takes no flags beyond `--help`. It runs the `ox-zero` it finds on the `PATH`, which must be 1.0.0 or later: earlier builds have no named engines. Installing or upgrading ox-zero is up to the user, so the TUI never downloads anything.

At start, it asks the build's [`info`](https://github.com/VladislavKorecky/ox-zero/blob/main/docs/design/cli.md#info) for its version and engines. The header names the version, and the engine picker offers the engines, starting on the first. A version whose major isn't 1, the one whose CLI the TUI speaks, is marked as untested in the header but used all the same. A build that can't answer `info`, such as one from before 1.0.0 or none at all, leaves the board playable without analysis, and the analysis panel says why.

## State

The TUI holds the game; the engine holds none of it.

- **History:** the moves played, as a single line, and a cursor marking the shown position. Playing a move from an earlier position discards the moves after it.
- **Status:** for every position it shows, the TUI takes the result, the side to move and the legal moves from oxox, so every move it plays is legal.
- **Analysis:** for every position it shows, the TUI also runs `ox-zero analyse --engine NAME --verbosity 2` with the picked engine and displays each progress report. The search runs until the shown position or the picked engine changes. Then the TUI kills the old search and starts a new one, so the analysis on screen always belongs to the shown position and engine. A finished game gets its exact evaluation at once. Analysis errors appear in the analysis panel.
- **Retrying:** showing the same position again, such as `Home` at the start or clicking the current move, retries its analysis if it failed and otherwise leaves it running.

Every game starts from the engine's default position, the empty 12×12 board.

## Engine processes

Every request is a fresh `ox-zero` process, as the [CLI](https://github.com/VladislavKorecky/ox-zero/blob/main/docs/design/cli.md) prescribes. Each runs in a process group of its own, and a request that is no longer wanted, such as the analysis of a position that is no longer shown, is ended by killing the whole group with SIGKILL. The group catches the engine's children too, such as when a local build is a wrapper script. SIGKILL rather than the engine's graceful stop, because nobody reads the final answer of a replaced search.

## Layout

One screen:

- **Header** naming the build, such as `ox-zero 1.0.0`, `…` until it answers, or `ox-zero unavailable` when it can't.
- **Eval bar** at the far left, level with the board's rows: X's share of the evaluation, `(eval + 1) / 2`, fills it from the bottom in X's colour, and O's share from the top in O's colour. While there is no evaluation, the bar is dimmed. The evaluation is from X's perspective, as the engine reports it.
- **Board** next to it, with row and column labels. X and O have their own colours, and the last move is highlighted. Hovering over a legal empty cell previews the mark of the side to move, in terminals that report mouse motion.
- **Side panel** on the right:
  - the engine picker, listing the build's engines. It appears once the build has answered, starting on the first engine. Picking one restarts the analysis with it;
  - the status line (`X to move`, `X wins`, `O wins`, `Draw`);
  - the analysis: the evaluation, the simulations and seconds searched, the five most visited moves with their share of the visits, and the start of the expected line of play;
  - the move list as numbered pairs, X's move then O's, under a `start` line. The shown position is highlighted.
- **Footer** with the key bindings.

Hiding the analysis hides the eval bar and the analysis panel, but keeps their space, so nothing else moves. The search keeps running while they're hidden.

## Controls

| Input | Action |
|---|---|
| Click a cell | Play there, if it is a legal move in the shown position. |
| Click a move or `start` in the list | Show the position after that move. |
| `←` / `→` | Step one move back or forward. |
| `Home` / `End` | Show the start or the position after the last move. |
| `Space` | Play the engine's current best move. With the analysis hidden, this is how the engine plays its turns: the longer it is shown a position before `Space`, the longer it has searched. |
| `h` | Hide the analysis, or show it again. |
| `n` | New game. |
| `q` | Quit. |

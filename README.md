# ox-zero-tui
A terminal analysis board for OXOX. The [ox-zero](https://github.com/VladislavKorecky/ox-zero) engine analyses whatever position is shown, and the rules come from [oxox](https://github.com/VladislavKorecky/oxox-lib).

```
uv tool install git+https://github.com/VladislavKorecky/ox-zero-tui
ox-zero-tui --engine 0.3.0     # a released engine, downloaded once
ox-zero-tui                    # ox-zero from the PATH
```

## Docs
- [Design](docs/design.md): the boundary with the engine and the rules, how to start it, the state it holds, how it runs engine processes, its layout and controls.
- [Development](docs/development.md): setting up the repository, running tests (with the mock engine or a real one) and lint, CI.

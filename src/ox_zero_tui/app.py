"""The TUI application: the board, the live analysis, the move list and the keys."""

from oxox import Result
from rich.text import Text
from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Footer, Header, Select, Static

from ox_zero_tui import analysis
from ox_zero_tui.board import Board
from ox_zero_tui.engine import EngineClient, EngineError, Report
from ox_zero_tui.eval_bar import EvalBar
from ox_zero_tui.history import History
from ox_zero_tui.move_list import MoveList
from ox_zero_tui.rules import Status, status

BOARD_SIZE = 12
"""The size of the CLI's default starting position, the empty board every game starts from."""
RESULTS = {Result.X_WINS: "X wins", Result.O_WINS: "O wins", Result.DRAW: "Draw"}
SUPPORTED_MAJOR = "1"
"""The ox-zero major version whose CLI the TUI speaks. Others get a warning, not a refusal."""


class OxZeroApp(App):
    """An open analysis board for OXOX: the engine analyses whatever position is shown.

    The app holds the game (its history and the shown position) and takes legality and
    results from oxox. It asks the build for its engines once, offers them in a picker, and
    for every position it shows runs the picked engine's `analyse` until the position or the
    engine changes. Hiding the analysis only hides it; the engine keeps searching.
    """

    TITLE = "ox-zero-tui"
    CSS = """
    #main {
        height: 1fr;
        padding: 1 2;
    }
    #side {
        width: auto;
        margin-left: 4;
    }
    #engine {
        width: 24;
        margin-bottom: 1;
    }
    #status {
        width: 24;
        margin-bottom: 1;
        text-style: bold;
    }
    #analysis {
        width: 24;
        /* Fixed, so the move list below doesn't jump as reports change length. */
        height: 12;
        margin-bottom: 1;
    }
    #moves {
        width: auto;
        height: 1fr;
    }
    """
    BINDINGS = [
        Binding("left", "back", "Back", priority=True),
        Binding("right", "forward", "Forward", priority=True),
        Binding("home", "start", "Start", priority=True),
        Binding("end", "end", "End", priority=True),
        # A priority binding, so Space plays even while the engine picker has focus.
        Binding("space", "play_best", "Best move", priority=True),
        Binding("h", "toggle_analysis", "Hide/show analysis"),
        Binding("n", "new_game", "New game"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, engine_command: list[str]) -> None:
        """Create the app, talking to the engine through `engine_command`."""
        super().__init__()
        self.engine = EngineClient(engine_command)
        self.history = History()
        self.status: Status = status((), BOARD_SIZE)
        self.engines: tuple[str, ...] = ()
        """The engines the picker offers: the build's, once it has listed them."""
        self.engine_name: str | None = None
        """The picked engine, None until the build has listed its engines."""
        self.engine_problem: str | None = None
        """Why the build's engines couldn't be listed, shown in place of the analysis."""
        self.report: Report | None = None
        """The latest analysis report on the shown position."""
        self.analysis_failed = False
        """Whether the shown position's analysis failed, so showing it again retries it."""

    def compose(self) -> ComposeResult:
        """The engine build above, the board on the left, the status, analysis and move
        list on the right, keys below."""
        yield Header()
        with Horizontal(id="main"):
            yield EvalBar(BOARD_SIZE)
            yield Board(BOARD_SIZE)
            with Vertical(id="side"):
                yield Static(id="status")
                # Plain text: it can carry engine output, which isn't markup.
                yield Static(id="analysis", markup=False)
                with VerticalScroll(id="moves", can_focus=False):
                    yield MoveList()
        yield Footer()

    def on_mount(self) -> None:
        """Show the starting position, then ask the build for its version and engines."""
        self.load(self.history)
        self.sub_title = "…"
        self.fetch_info()

    @work(group="info")
    async def fetch_info(self) -> None:
        """Name the build in the header and offer its engines, picking the first.

        A build that can't answer leaves the board playable, without analysis.
        """
        try:
            info = await self.engine.info()
        except EngineError as error:
            if not self.query("#side"):  # the app closed while the build answered
                return
            self.sub_title = "ox-zero unavailable"
            self.engine_problem = f"Engine error\n{error}"
            self.query_one("#analysis", Static).update(self.engine_problem)
            return
        if not self.query("#side"):  # the app closed while the build answered
            return
        major = info.version.partition(".")[0]
        untested = "" if major == SUPPORTED_MAJOR else " (untested major version)"
        self.sub_title = f"ox-zero {info.version}{untested}"
        self.engines = info.engines
        # Built only now, with the engines, so it has no blank choice; it starts on the first
        # engine and posts Select.Changed, which starts the analysis.
        # Names are shown as plain text: they come from the build, and aren't markup.
        options = ((Text(name), name) for name in info.engines)
        picker = Select(options, allow_blank=False, id="engine")
        await self.query_one("#side").mount(picker, before="#status")

    def on_select_changed(self, event: Select.Changed) -> None:
        """Analyse the shown position with the picked engine."""
        if event.select.id != "engine" or event.value == Select.NULL:
            return
        self.engine_name = str(event.value)
        self.restart_analysis()

    def show(self, history: History) -> None:
        """Make `history` current, unless it is unchanged, as when stepping back from the
        start: then the running analysis carries on, or is retried if it failed.

        A retry uses the current history object, as workers check identity for staleness."""
        if history != self.history:
            self.load(history)
            return
        if self.analysis_failed:
            self.restart_analysis()

    def load(self, history: History) -> None:
        """Make `history` current, redraw it with its status, and start the shown position's
        analysis, which replaces any analysis still running."""
        self.history = history
        self.status = status(history.shown, BOARD_SIZE)
        self.query_one(Board).show(history.shown)
        self.query_one(MoveList).show(history)
        self.query_one("#status", Static).update(_describe(self.status))
        self.query_one(Board).set_playable(self.status.legal, self.status.to_move)
        self.restart_analysis()

    def restart_analysis(self) -> None:
        """Clear the analysis and start the picked engine on the shown position, replacing
        any analysis still running. Without a picked engine, show why there is none."""
        self.analysis_failed = False
        self.report = None
        self.query_one(EvalBar).show(None)
        self.query_one("#analysis", Static).update(self.engine_problem or "…")
        if self.engine_name is not None:
            self.run_analysis(self.history, self.engine_name)

    # TODO: the search runs as long as the position is shown, and its tree grows by about
    # 7.5 MB a second, so a TUI left open on one position runs out of memory. A simulation
    # cap here, or a bounded tree in the engine, would fix it (#37).
    @work(exclusive=True, group="analysis")
    async def run_analysis(self, history: History, engine: str) -> None:
        """Analyse the shown position with `engine` until either changes, displaying every
        report."""

        def current() -> bool:
            """Whether the position and engine are still the ones shown, on a screen that
            is still up: a closing app can end a search after its widgets are gone."""
            return (
                history is self.history
                and engine == self.engine_name
                and bool(self.query("#analysis"))
            )

        def on_report(report: Report) -> None:
            """Display a report, unless the position or engine has changed since."""
            if current():
                self.report = report
                self.query_one(EvalBar).show(report.eval)
                self.query_one("#analysis", Static).update(analysis.describe(report))

        try:
            await self.engine.analyse(history.shown, engine, on_report)
        except EngineError as error:
            if current():
                self.analysis_failed = True
                # The failed search's last report no longer stands.
                self.report = None
                self.query_one(EvalBar).show(None)
                self.query_one("#analysis", Static).update(f"Engine error\n{error}")

    def on_board_clicked(self, event: Board.Clicked) -> None:
        """Play the clicked cell if it is a legal move in the shown position."""
        if event.cell in self.status.legal:
            self.show(self.history.play(event.cell))

    def on_move_list_clicked(self, event: MoveList.Clicked) -> None:
        """Show the position after the clicked move."""
        self.show(self.history.go(event.ply))

    def action_back(self) -> None:
        """Show the position one move earlier."""
        self.show(self.history.back())

    def action_forward(self) -> None:
        """Show the position one move later."""
        self.show(self.history.forward())

    def action_start(self) -> None:
        """Show the starting position."""
        self.show(self.history.start())

    def action_end(self) -> None:
        """Show the position after the last move."""
        self.show(self.history.end())

    def action_play_best(self) -> None:
        """Play the engine's current best move in the shown position."""
        best = None if self.report is None else self.report.best
        if best in self.status.legal:
            self.show(self.history.play(best))

    def action_toggle_analysis(self) -> None:
        """Hide the engine's thoughts, or show them again. The analysis keeps running.

        Hidden widgets keep their space, so the board and move list don't move.
        """
        for widget in (self.query_one(EvalBar), self.query_one("#analysis")):
            widget.visible = not widget.visible

    def action_new_game(self) -> None:
        """Start over from the empty board."""
        self.show(History())


def _describe(status: Status) -> str:
    """The status line for a position: whose turn it is, or the result."""
    if status.to_move is not None:
        return f"{status.to_move.upper()} to move"
    return RESULTS[status.result]

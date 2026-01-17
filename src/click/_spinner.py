"""
Loading spinner implementation for CLI applications.

This module provides animated spinners for indicating background work
where the total progress is unknown (e.g., API calls, file I/O).
"""

from __future__ import annotations

import os
import threading
import typing as t
from io import StringIO
from types import TracebackType

from ._compat import _default_text_stdout
from ._compat import isatty
from ._compat import term_len
from .utils import echo

if os.name == "nt":
    HIDE_CURSOR = ""
    SHOW_CURSOR = ""
else:
    HIDE_CURSOR = "\033[?25l"
    SHOW_CURSOR = "\033[?25h"


SPINNER_STYLES: dict[str, tuple[str, ...]] = {
    "arc": ("◜", "◠", "◝", "◞", "◡", "◟"),
    "arrow": ("←", "↖", "↑", "↗", "→", "↘", "↓", "↙"),
    "balloon": (".", "o", "O", "@", "*"),
    "bar": ("▁", "▂", "▃", "▄", "▅", "▆", "▇", "█", "▇", "▆", "▅", "▄", "▃", "▂"),
    "bounce": ("⠁", "⠂", "⠄", "⠂"),
    "box_bounce": ("▖", "▘", "▝", "▗"),
    "circle": ("◐", "◓", "◑", "◒"),
    "clock": ("🕐", "🕑", "🕒", "🕓", "🕔", "🕕", "🕖", "🕗", "🕘", "🕙", "🕚", "🕛"),
    "dots": ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"),
    "dots2": ("⣾", "⣽", "⣻", "⢿", "⡿", "⣟", "⣯", "⣷"),
    "earth": ("🌍", "🌎", "🌏"),
    "flip": ("_", "_", "_", "-", "`", "`", "'", "´", "-", "_", "_", "_"),
    "grow_horizontal": ("▏", "▎", "▍", "▌", "▋", "▊", "▉", "▊", "▋", "▌", "▍", "▎"),
    "grow_vertical": ("▁", "▃", "▄", "▅", "▆", "▇", "▆", "▅", "▄", "▃"),
    "hamburger": ("☱", "☲", "☴"),
    "line": ("-", "\\", "|", "/"),
    "moon": ("🌑", "🌒", "🌓", "🌔", "🌕", "🌖", "🌗", "🌘"),
    "pipe": ("┤", "┘", "┴", "└", "├", "┌", "┬", "┐"),
    "pulse": ("█", "▓", "▒", "░", "▒", "▓"),
    "simple_dots": (".", "..", "...", ""),
    "simple_dots_scrolling": (".  ", ".. ", "...", " ..", "  .", "   "),
    "square": ("◰", "◳", "◲", "◱"),
    "star": ("✶", "✸", "✹", "✺", "✹", "✷"),
    "toggle": ("⊶", "⊷"),
}


# Type alias for color values
ColorType = int | tuple[int, int, int] | str | None


def colorize_frames(
    frames: tuple[str, ...] | list[str],
    fg: ColorType | list[ColorType] | tuple[ColorType, ...] = None,
    bg: ColorType | list[ColorType] | tuple[ColorType, ...] = None,
    bold: bool | None = None,
    dim: bool | None = None,
    underline: bool | None = None,
    overline: bool | None = None,
    italic: bool | None = None,
    blink: bool | None = None,
    reverse: bool | None = None,
    strikethrough: bool | None = None,
) -> tuple[str, ...]:
    """Apply ANSI styling to spinner animation frames.

    This function pre-applies colors and styles to animation frames, which is
    more efficient than styling each frame during animation. All style parameters
    match those of :func:`click.style`.

    Colors can be specified as a single value (applied to all frames) or as a
    list/tuple of colors that cycle through the frames, enabling multi-color
    and rainbow effects.

    Example::

        import click
        from click._spinner import colorize_frames, SPINNER_STYLES

        # Single color for all frames
        cyan_dots = colorize_frames(SPINNER_STYLES["dots"], fg="cyan")
        with click.spinner("Loading", frames=cyan_dots):
            do_work()

        # Different color per frame (cycles if fewer colors than frames)
        rainbow = colorize_frames(
            SPINNER_STYLES["dots"],
            fg=["red", "yellow", "green", "cyan", "blue", "magenta"]
        )
        with click.spinner("Rainbow", frames=rainbow):
            do_work()

        # RGB gradient effect
        gradient = colorize_frames(
            SPINNER_STYLES["bar"],
            fg=[(255, 0, 0), (255, 127, 0), (255, 255, 0), (0, 255, 0)]
        )
        with click.spinner("Gradient", frames=gradient):
            do_work()

    :param frames: Animation frames to colorize.
    :param fg: Foreground color(s). Can be a single color (name, 256-color int,
        or RGB tuple) applied to all frames, or a list/tuple of colors that
        cycle through the frames.
    :param bg: Background color(s). Same format as ``fg``.
    :param bold: Enable bold text.
    :param dim: Enable dim text.
    :param underline: Enable underline.
    :param overline: Enable overline.
    :param italic: Enable italic.
    :param blink: Enable blinking.
    :param reverse: Enable reverse video.
    :param strikethrough: Enable strikethrough.
    :return: Tuple of styled frames.
    """
    from .termui import style

    def is_color_list(val: t.Any) -> bool:
        """Check if value is a list/tuple of colors (not an RGB tuple)."""
        if not isinstance(val, (list, tuple)):
            return False
        # RGB tuples have exactly 3 integers
        if len(val) == 3 and all(isinstance(x, int) for x in val):
            return False
        return True

    def get_color_for_frame(
        colors: ColorType | list[ColorType] | tuple[ColorType, ...],
        index: int,
    ) -> ColorType:
        """Get the color for a specific frame index."""
        if is_color_list(colors):
            color_list = t.cast("list[ColorType] | tuple[ColorType, ...]", colors)
            return color_list[index % len(color_list)]
        return t.cast("ColorType", colors)

    styled = []
    for i, frame in enumerate(frames):
        frame_fg = get_color_for_frame(fg, i)
        frame_bg = get_color_for_frame(bg, i)
        styled.append(
            style(
                frame,
                fg=frame_fg,
                bg=frame_bg,
                bold=bold,
                dim=dim,
                underline=underline,
                overline=overline,
                italic=italic,
                blink=blink,
                reverse=reverse,
                strikethrough=strikethrough,
            )
        )
    return tuple(styled)


class Spinner:
    """A loading spinner that displays an animation while work is being done.

    Use as a context manager to automatically start and stop the animation::

        with Spinner(label="Loading") as spinner:
            do_work()
            spinner.update("Still working...")  # optionally update the label

    The spinner runs in a background thread and updates the display at regular
    intervals. When the context manager exits, the spinner stops and a final
    message is displayed.
    """

    def __init__(
        self,
        label: str = "",
        style: str = "dots",
        frames: tuple[str, ...] | list[str] | None = None,
        interval: float = 0.1,
        file: t.TextIO | None = None,
        color: bool | None = None,
        spinner_color: str | None = None,
        hidden: bool = False,
        finished_text: str = "done",
        failed_text: str = "failed",
    ) -> None:
        """
        :param label: Text to show next to the spinner.
        :param style: Name of a built-in spinner style. Use :func:`spinner_styles`
            to see available options.
        :param frames: Custom animation frames. If provided, overrides ``style``.
            Use :func:`colorize_frames` to add colors to custom or built-in frames.
        :param interval: Time in seconds between frame updates.
        :param file: File to write to. Defaults to stdout.
        :param color: Whether to use ANSI color codes.
        :param spinner_color: Color for the spinner character (e.g., "green", "cyan").
            For more control over styling, use :func:`colorize_frames` with the
            ``frames`` parameter instead.
        :param hidden: If True, don't display anything.
        :param finished_text: Text to show when spinner completes successfully.
        :param failed_text: Text to show when spinner exits with an exception.
        """
        if frames is not None:
            self.frames = tuple(frames)
        elif style in SPINNER_STYLES:
            self.frames = SPINNER_STYLES[style]
        else:
            available = ", ".join(sorted(SPINNER_STYLES.keys()))
            raise ValueError(
                f"Unknown spinner style {style!r}. Available styles: {available}"
            )

        self.label = label
        self.interval = interval
        self.color = color
        self.spinner_color = spinner_color
        self.hidden = hidden
        self.finished_text = finished_text
        self.failed_text = failed_text

        if file is None:
            file = _default_text_stdout()
            if file is None:
                file = StringIO()

        self.file = file
        self._is_atty = isatty(self.file)
        self._frame_index = 0
        self._thread: threading.Thread | None = None
        self._stop_event: threading.Event | None = None
        self._lock = threading.Lock()
        self._started = False
        self._max_width = 0

    def _get_frame(self) -> str:
        frame = self.frames[self._frame_index % len(self.frames)]
        if self.spinner_color:
            from .termui import style

            frame = style(frame, fg=self.spinner_color)
        return frame

    def _format_line(self, frame: str | None = None) -> str:
        if frame is None:
            frame = self._get_frame()
        if self.label:
            return f"{frame} {self.label}"
        return frame

    def _render(self) -> None:
        if self.hidden or not self._is_atty:
            return

        line = self._format_line()
        line_len = term_len(line)
        if line_len > self._max_width:
            self._max_width = line_len

        padding = " " * (self._max_width - line_len)
        echo(
            f"\r{HIDE_CURSOR}{line}{padding}",
            file=self.file,
            color=self.color,
            nl=False,
        )
        self.file.flush()

    def _spin(self) -> None:
        while not self._stop_event.wait(self.interval):
            with self._lock:
                self._frame_index += 1
                self._render()

    def start(self) -> None:
        """Start the spinner animation."""
        if self._started:
            return

        self._started = True

        if self.hidden:
            return

        if not self._is_atty:
            if self.label:
                echo(self.label, file=self.file, color=self.color)
            return

        self._stop_event = threading.Event()
        self._render()
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()

    def stop(self, failed: bool = False) -> None:
        """Stop the spinner animation.

        :param failed: If True, show the failed text instead of finished text.
        """
        if not self._started:
            return

        if self._thread is not None and self._stop_event is not None:
            self._stop_event.set()
            self._thread.join()
            self._thread = None
            self._stop_event = None

        if self.hidden or not self._is_atty:
            return

        # Clear the line and show final status
        status_text = self.failed_text if failed else self.finished_text
        if self.label:
            final_line = (
                f"✓ {self.label} {status_text}"
                if not failed
                else f"✗ {self.label} {status_text}"
            )
        else:
            final_line = f"✓ {status_text}" if not failed else f"✗ {status_text}"

        final_len = term_len(final_line)
        padding = " " * max(0, self._max_width - final_len)
        echo(
            f"\r{final_line}{padding}{SHOW_CURSOR}",
            file=self.file,
            color=self.color,
        )
        self.file.flush()

    def update(self, label: str) -> None:
        """Update the spinner label.

        :param label: New label text to display.
        """
        with self._lock:
            self.label = label
            if self._is_atty and not self.hidden:
                self._render()

    def __enter__(self) -> Spinner:
        self.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.stop(failed=exc_type is not None)

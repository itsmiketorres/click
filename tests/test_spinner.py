import io
import time

import pytest

import click
import click._spinner


def test_spinner_styles_available():
    """Test that spinner_styles returns a non-empty sorted list."""
    styles = click.spinner_styles()
    assert isinstance(styles, list)
    assert len(styles) > 0
    assert styles == sorted(styles)
    assert "dots" in styles
    assert "line" in styles


def test_spinner_invalid_style():
    """Test that an invalid style raises ValueError."""
    with pytest.raises(ValueError, match="Unknown spinner style"):
        click.spinner(style="nonexistent_style")


def test_spinner_custom_frames():
    """Test that custom frames work."""
    frames = ["a", "b", "c"]
    sp = click.spinner(frames=frames)
    assert sp.frames == tuple(frames)


def test_spinner_custom_frames_override_style():
    """Test that custom frames override the style parameter."""
    frames = ["x", "y"]
    sp = click.spinner(style="dots", frames=frames)
    assert sp.frames == tuple(frames)


def test_spinner_default_style():
    """Test that the default style is 'dots'."""
    sp = click.spinner()
    assert sp.frames == click._spinner.SPINNER_STYLES["dots"]


def test_spinner_context_manager_non_tty():
    """Test spinner in non-TTY mode just prints the label."""
    output = io.StringIO()
    with click.spinner("Loading", file=output):
        time.sleep(0.05)
    assert output.getvalue() == "Loading\n"


def test_spinner_context_manager_no_label_non_tty():
    """Test spinner with no label in non-TTY mode."""
    output = io.StringIO()
    with click.spinner(file=output):
        time.sleep(0.05)
    assert output.getvalue() == ""


def test_spinner_hidden():
    """Test that hidden spinner produces no output."""
    output = io.StringIO()
    with click.spinner("Hidden", file=output, hidden=True):
        time.sleep(0.05)
    assert output.getvalue() == ""


def test_spinner_update_label_non_tty():
    """Test that update works but doesn't change output in non-TTY mode."""
    output = io.StringIO()
    with click.spinner("Step 1", file=output) as sp:
        time.sleep(0.05)
        sp.update("Step 2")
        time.sleep(0.05)
    # Non-TTY only shows the initial label
    assert output.getvalue() == "Step 1\n"


def test_spinner_all_builtin_styles():
    """Test that all built-in styles are valid and can create spinners."""
    for style in click.spinner_styles():
        sp = click.spinner(style=style)
        assert len(sp.frames) > 0


def test_spinner_tty_mode(monkeypatch):
    """Test spinner animation runs in TTY mode."""
    output = io.StringIO()
    monkeypatch.setattr(click._spinner, "isatty", lambda _: True)

    with click.spinner("Loading", file=output, interval=0.05) as sp:
        time.sleep(0.15)  # Let a few frames render

    result = output.getvalue()
    # Should contain the spinner frames and final status
    assert "Loading" in result
    assert "done" in result


def test_spinner_tty_mode_with_color(monkeypatch):
    """Test spinner with color in TTY mode."""
    output = io.StringIO()
    monkeypatch.setattr(click._spinner, "isatty", lambda _: True)

    with click.spinner("Loading", file=output, spinner_color="green"):
        time.sleep(0.05)

    result = output.getvalue()
    assert "Loading" in result


def test_spinner_exception_shows_failed(monkeypatch):
    """Test that an exception shows the failed text."""
    output = io.StringIO()
    monkeypatch.setattr(click._spinner, "isatty", lambda _: True)

    try:
        with click.spinner("Working", file=output, failed_text="error"):
            raise ValueError("test error")
    except ValueError:
        pass

    result = output.getvalue()
    assert "error" in result
    assert "✗" in result


def test_spinner_success_shows_checkmark(monkeypatch):
    """Test that successful completion shows checkmark."""
    output = io.StringIO()
    monkeypatch.setattr(click._spinner, "isatty", lambda _: True)

    with click.spinner("Working", file=output, finished_text="complete"):
        time.sleep(0.05)

    result = output.getvalue()
    assert "complete" in result
    assert "✓" in result


def test_spinner_custom_finished_failed_text(monkeypatch):
    """Test custom finished and failed text."""
    output = io.StringIO()
    monkeypatch.setattr(click._spinner, "isatty", lambda _: True)

    with click.spinner(
        "Task",
        file=output,
        finished_text="success!",
        failed_text="failure!",
    ):
        pass

    result = output.getvalue()
    assert "success!" in result


def test_spinner_interval():
    """Test that interval parameter is set correctly."""
    sp = click.spinner(interval=0.5)
    assert sp.interval == 0.5


def test_spinner_start_stop_manual():
    """Test manual start and stop."""
    output = io.StringIO()
    sp = click.spinner("Manual", file=output)
    sp.start()
    time.sleep(0.05)
    sp.stop()
    # In non-TTY mode, should just print label
    assert output.getvalue() == "Manual\n"


def test_spinner_double_start():
    """Test that starting twice doesn't cause issues."""
    output = io.StringIO()
    sp = click.spinner("Test", file=output)
    sp.start()
    sp.start()  # Should be a no-op
    sp.stop()
    assert output.getvalue() == "Test\n"


def test_spinner_stop_without_start():
    """Test that stopping without starting doesn't cause issues."""
    output = io.StringIO()
    sp = click.spinner("Test", file=output)
    sp.stop()  # Should be a no-op
    assert output.getvalue() == ""


@pytest.mark.parametrize("style", click.spinner_styles())
def test_spinner_style_frames_not_empty(style):
    """Test that each style has at least one frame."""
    sp = click.spinner(style=style)
    assert len(sp.frames) > 0
    for frame in sp.frames:
        assert isinstance(frame, str)


def test_colorize_frames_basic():
    """Test that colorize_frames applies color codes."""
    frames = ("a", "b", "c")
    colored = click.colorize_frames(frames, fg="cyan")
    assert len(colored) == 3
    # ANSI escape codes should be present
    assert "\x1b[" in colored[0]
    assert "a" in colored[0]


def test_colorize_frames_with_spinner_styles():
    """Test colorize_frames with built-in spinner styles."""
    from click._spinner import SPINNER_STYLES

    colored = click.colorize_frames(SPINNER_STYLES["dots"], fg="green", bold=True)
    assert len(colored) == len(SPINNER_STYLES["dots"])
    # Each frame should have ANSI codes
    for frame in colored:
        assert "\x1b[" in frame


def test_colorize_frames_all_options():
    """Test colorize_frames with all styling options."""
    frames = ("x",)
    colored = click.colorize_frames(
        frames,
        fg="red",
        bg="white",
        bold=True,
        dim=True,
        underline=True,
        italic=True,
    )
    assert len(colored) == 1
    assert "x" in colored[0]
    assert "\x1b[" in colored[0]


def test_colorize_frames_returns_tuple():
    """Test that colorize_frames returns a tuple."""
    frames = ["a", "b"]
    colored = click.colorize_frames(frames, fg="blue")
    assert isinstance(colored, tuple)


def test_spinner_with_colorized_frames(monkeypatch):
    """Test spinner using pre-colorized frames."""
    from click._spinner import SPINNER_STYLES

    output = io.StringIO()
    monkeypatch.setattr(click._spinner, "isatty", lambda _: True)

    colored = click.colorize_frames(SPINNER_STYLES["dots"], fg="magenta")
    with click.spinner("Colored", frames=colored, file=output):
        time.sleep(0.05)

    result = output.getvalue()
    assert "Colored" in result


def test_colorize_frames_multi_color():
    """Test colorize_frames with multiple colors."""
    frames = ("a", "b", "c", "d")
    colors = ["red", "green", "blue"]
    colored = click.colorize_frames(frames, fg=colors)

    assert len(colored) == 4
    # Each frame should have different color codes
    # Colors cycle: red, green, blue, red
    for frame in colored:
        assert "\x1b[" in frame


def test_colorize_frames_multi_color_cycles():
    """Test that colors cycle when fewer colors than frames."""
    frames = ("1", "2", "3", "4", "5", "6")
    colors = ["red", "cyan"]  # Only 2 colors for 6 frames
    colored = click.colorize_frames(frames, fg=colors)

    assert len(colored) == 6
    # All frames should be styled
    for frame in colored:
        assert "\x1b[" in frame


def test_colorize_frames_rgb_list():
    """Test colorize_frames with a list of RGB tuples."""
    frames = ("x", "y", "z")
    rgb_colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255)]
    colored = click.colorize_frames(frames, fg=rgb_colors)

    assert len(colored) == 3
    # Each frame should have RGB color codes
    for frame in colored:
        assert "\x1b[" in frame
        assert "38;2;" in frame  # RGB color code marker


def test_colorize_frames_single_rgb_not_treated_as_list():
    """Test that a single RGB tuple is not treated as a color list."""
    frames = ("a", "b", "c")
    single_rgb = (255, 128, 0)  # Single orange color
    colored = click.colorize_frames(frames, fg=single_rgb)

    assert len(colored) == 3
    # All frames should have the same RGB color
    for frame in colored:
        assert "38;2;255;128;0" in frame


def test_colorize_frames_mixed_color_types():
    """Test colorize_frames with mixed color types in list."""
    frames = ("a", "b", "c")
    mixed_colors = ["red", (0, 255, 0), "blue"]
    colored = click.colorize_frames(frames, fg=mixed_colors)

    assert len(colored) == 3
    assert "a" in colored[0]
    assert "b" in colored[1]
    assert "c" in colored[2]


def test_colorize_frames_multi_color_bg():
    """Test colorize_frames with multiple background colors."""
    frames = ("1", "2")
    bg_colors = ["red", "blue"]
    colored = click.colorize_frames(frames, fg="white", bg=bg_colors)

    assert len(colored) == 2
    # Both frames should have styling
    for frame in colored:
        assert "\x1b[" in frame

"""
Built-in help plugins included with Click.
"""

from __future__ import annotations

import sys

from .base import HelpContext
from .base import HelpPlugin


class ColorHelpPlugin(HelpPlugin):
    """Plugin that adds ANSI color to help output.

    This is a reference implementation showing how to create a color theme.
    Enable with `register_plugin(ColorHelpPlugin())`.
    """

    name = "color-help"
    priority = 100  # Run after default processing

    # ANSI color codes
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"

    def __init__(
        self,
        usage_color: str = CYAN,
        heading_color: str = YELLOW,
        option_color: str = GREEN,
        command_color: str = BLUE,
        metavar_color: str = MAGENTA,
    ):
        self.usage_color = usage_color
        self.heading_color = heading_color
        self.option_color = option_color
        self.command_color = command_color
        self.metavar_color = metavar_color

    def _should_color(self, ctx: HelpContext) -> bool:
        """Check if color output is enabled."""
        if ctx.color is False:
            return False
        if ctx.color is True:
            return True
        # Auto-detect: check if stdout is a TTY
        return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

    def process_usage(self, usage: str, ctx: HelpContext) -> str:
        if not self._should_color(ctx):
            return usage
        # Color "Usage:" prefix
        if usage.startswith("Usage:"):
            return f"{self.BOLD}{self.usage_color}Usage:{self.RESET}{usage[6:]}"
        return usage

    def process_heading(self, heading: str, ctx: HelpContext) -> str:
        if not self._should_color(ctx):
            return heading
        return f"{self.BOLD}{self.heading_color}{heading}{self.RESET}"

    def process_option(
        self, name: str, help_text: str, ctx: HelpContext
    ) -> tuple[str, str]:
        if not self._should_color(ctx):
            return name, help_text
        # Color option flags
        colored_name = f"{self.option_color}{name}{self.RESET}"
        return colored_name, help_text

    def process_command(
        self, name: str, help_text: str, ctx: HelpContext
    ) -> tuple[str, str]:
        if not self._should_color(ctx):
            return name, help_text
        colored_name = f"{self.command_color}{name}{self.RESET}"
        return colored_name, help_text


class CompactHelpPlugin(HelpPlugin):
    """Plugin that creates more compact help output.

    Reduces vertical spacing and uses shorter formats.
    """

    name = "compact-help"
    priority = 90

    def post_process(self, full_help: str, ctx: HelpContext) -> str:
        # Remove double blank lines
        while "\n\n\n" in full_help:
            full_help = full_help.replace("\n\n\n", "\n\n")
        return full_help

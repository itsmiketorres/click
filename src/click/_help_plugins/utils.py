"""
Utility classes and functions for the help plugin system.
"""

from __future__ import annotations

import collections.abc as cabc
import typing as t
from contextlib import contextmanager

from .base import HelpContext
from .manager import HelpPluginManager
from .manager import get_plugin_manager

if t.TYPE_CHECKING:
    from ..core import Command
    from ..core import Context
    from ..formatting import HelpFormatter


def make_help_context(
    command: Command, click_ctx: Context, formatter: HelpFormatter
) -> HelpContext:
    """Create a HelpContext from Click objects.

    This is a utility function to create the HelpContext needed by plugins.

    :param command: The command being documented
    :param click_ctx: The Click context
    :param formatter: The formatter being used
    :returns: A HelpContext instance
    """
    return HelpContext(
        command=command,
        click_ctx=click_ctx,
        formatter=formatter,
        terminal_width=formatter.width,
        color=click_ctx.color,
    )


class PluginAwareHelpFormatter:
    """A HelpFormatter wrapper that integrates with the plugin system.

    This class wraps the standard HelpFormatter and calls plugin hooks
    at appropriate points during help generation. It's used internally
    by the plugin-aware command classes.
    """

    def __init__(
        self,
        formatter: HelpFormatter,
        ctx: HelpContext,
        manager: HelpPluginManager | None = None,
    ):
        self.formatter = formatter
        self.help_ctx = ctx
        self.manager = manager or get_plugin_manager()

    def write(self, string: str) -> None:
        self.formatter.write(string)

    def indent(self) -> None:
        self.formatter.indent()

    def dedent(self) -> None:
        self.formatter.dedent()

    def write_usage(
        self, prog: str, args: str = "", prefix: str | None = None
    ) -> None:
        # Build usage string
        if prefix is None:
            from gettext import gettext as _

            prefix = f"{_('Usage:')} "

        usage = f"{prefix}{prog} {args}".rstrip()
        usage = self.manager.process_usage(usage, self.help_ctx)

        # Write to underlying formatter manually
        self.formatter.write(usage)
        self.formatter.write("\n")

    def write_heading(self, heading: str) -> None:
        heading = self.manager.process_heading(heading, self.help_ctx)
        indent = " " * self.formatter.current_indent
        self.formatter.write(f"{indent}{heading}:\n")

    def write_paragraph(self) -> None:
        self.formatter.write_paragraph()

    def write_text(self, text: str) -> None:
        text = self.manager.process_description(text, self.help_ctx)
        self.formatter.write_text(text)

    def write_dl(
        self,
        rows: cabc.Sequence[tuple[str, str]],
        col_max: int = 30,
        col_spacing: int = 2,
    ) -> None:
        # Process each row through plugins
        processed_rows = []
        for name, help_text in rows:
            # Try to determine if this is an option or command
            if name.startswith("-") or name.startswith("/"):
                name, help_text = self.manager.process_option(
                    name, help_text, self.help_ctx
                )
            else:
                name, help_text = self.manager.process_command(
                    name, help_text, self.help_ctx
                )
            processed_rows.append((name, help_text))

        self.formatter.write_dl(processed_rows, col_max, col_spacing)

    @contextmanager
    def section(self, name: str) -> cabc.Iterator[None]:
        self.write_paragraph()
        self.write_heading(name)
        self.indent()
        try:
            yield
        finally:
            self.dedent()

    @contextmanager
    def indentation(self) -> cabc.Iterator[None]:
        self.indent()
        try:
            yield
        finally:
            self.dedent()

    def getvalue(self) -> str:
        value = self.formatter.getvalue()
        return self.manager.post_process(value, self.help_ctx)

    # Proxy remaining attributes to the underlying formatter
    def __getattr__(self, name: str) -> t.Any:
        return getattr(self.formatter, name)

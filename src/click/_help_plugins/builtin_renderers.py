"""
Built-in help renderers included with Click.
"""

from __future__ import annotations

from .base import HelpContext
from .base import HelpRenderer


class MarkdownHelpRenderer(HelpRenderer):
    """Renderer that outputs help in Markdown format.

    Example output::

        # mycommand

        My command description.

        ## Usage

        ```
        mycommand [OPTIONS] COMMAND [ARGS]...
        ```

        ## Options

        | Option | Description |
        |--------|-------------|
        | `--help` | Show this message and exit. |

        ## Commands

        | Command | Description |
        |---------|-------------|
        | `init` | Initialize the project. |
    """

    name = "markdown"

    def render(self, ctx: HelpContext) -> str:
        from ..core import Group

        cmd = ctx.command
        lines: list[str] = []

        # Title
        prog_name = ctx.click_ctx.info_name or cmd.name or "command"
        lines.append(f"# {prog_name}")
        lines.append("")

        # Description
        if cmd.help:
            import inspect

            help_text = inspect.cleandoc(cmd.help).partition("\f")[0]
            lines.append(help_text)
            lines.append("")

        # Usage
        lines.append("## Usage")
        lines.append("")
        lines.append("```")
        lines.append(cmd.get_usage(ctx.click_ctx))
        lines.append("```")
        lines.append("")

        # Options
        params = cmd.get_params(ctx.click_ctx)
        options = [p for p in params if hasattr(p, "opts") and p.opts]
        if options:
            lines.append("## Options")
            lines.append("")
            lines.append("| Option | Description |")
            lines.append("|--------|-------------|")
            for param in options:
                record = param.get_help_record(ctx.click_ctx)
                if record:
                    opt_str, help_str = record
                    # Escape pipe characters in markdown
                    opt_str = opt_str.replace("|", "\\|")
                    help_str = help_str.replace("|", "\\|")
                    lines.append(f"| `{opt_str}` | {help_str} |")
            lines.append("")

        # Commands (for groups)
        if isinstance(cmd, Group):
            subcommands = []
            for name in cmd.list_commands(ctx.click_ctx):
                subcmd = cmd.get_command(ctx.click_ctx, name)
                if subcmd and not subcmd.hidden:
                    subcommands.append((name, subcmd))

            if subcommands:
                lines.append("## Commands")
                lines.append("")
                lines.append("| Command | Description |")
                lines.append("|---------|-------------|")
                for name, subcmd in subcommands:
                    help_str = subcmd.get_short_help_str(limit=60)
                    help_str = help_str.replace("|", "\\|")
                    lines.append(f"| `{name}` | {help_str} |")
                lines.append("")

        # Epilog
        if cmd.epilog:
            import inspect

            lines.append("---")
            lines.append("")
            lines.append(inspect.cleandoc(cmd.epilog))
            lines.append("")

        return "\n".join(lines)


class ManPageRenderer(HelpRenderer):
    """Renderer that outputs help in man page (groff) format.

    This can be piped through `groff -man -Tascii` to render.
    """

    name = "man"

    def render(self, ctx: HelpContext) -> str:
        from ..core import Group

        cmd = ctx.command
        prog_name = ctx.click_ctx.info_name or cmd.name or "command"
        lines: list[str] = []

        # Man page header
        lines.append(f'.TH "{prog_name.upper()}" "1" "" "" "User Commands"')
        lines.append("")

        # Name section
        lines.append(".SH NAME")
        short_help = cmd.get_short_help_str(limit=60) if cmd.help else prog_name
        lines.append(f"{prog_name} \\- {short_help}")
        lines.append("")

        # Synopsis
        lines.append(".SH SYNOPSIS")
        lines.append(f".B {prog_name}")
        usage = cmd.get_usage(ctx.click_ctx)
        # Extract just the arguments part
        if " " in usage:
            args = usage.split(" ", 2)[-1] if "Usage:" in usage else usage
            lines.append(f"{args}")
        lines.append("")

        # Description
        if cmd.help:
            import inspect

            lines.append(".SH DESCRIPTION")
            help_text = inspect.cleandoc(cmd.help).partition("\f")[0]
            # Escape special groff characters
            help_text = help_text.replace("\\", "\\\\")
            help_text = help_text.replace("-", "\\-")
            lines.append(help_text)
            lines.append("")

        # Options
        params = cmd.get_params(ctx.click_ctx)
        options = [p for p in params if hasattr(p, "opts") and p.opts]
        if options:
            lines.append(".SH OPTIONS")
            for param in options:
                record = param.get_help_record(ctx.click_ctx)
                if record:
                    opt_str, help_str = record
                    opt_str = opt_str.replace("-", "\\-")
                    help_str = help_str.replace("-", "\\-")
                    lines.append(".TP")
                    lines.append(f".B {opt_str}")
                    lines.append(help_str)
            lines.append("")

        # Commands (for groups)
        if isinstance(cmd, Group):
            subcommands = []
            for name in cmd.list_commands(ctx.click_ctx):
                subcmd = cmd.get_command(ctx.click_ctx, name)
                if subcmd and not subcmd.hidden:
                    subcommands.append((name, subcmd))

            if subcommands:
                lines.append(".SH COMMANDS")
                for name, subcmd in subcommands:
                    help_str = subcmd.get_short_help_str(limit=60)
                    help_str = help_str.replace("-", "\\-")
                    lines.append(".TP")
                    lines.append(f".B {name}")
                    lines.append(help_str)
                lines.append("")

        return "\n".join(lines)

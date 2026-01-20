#!/usr/bin/env python
"""
Custom Help Plugin Demo

This example demonstrates how to create and use custom help plugins
to transform Click's --help output. Run with:

    python custom_help.py --help
    python custom_help.py greet --help
    python custom_help.py demo emoji
    python custom_help.py demo boxed
    python custom_help.py demo markdown
"""

import click
from click import (
    HelpContext,
    HelpPlugin,
    HelpRenderer,
    PluginAwareGroup,
    PluginAwareCommand,
    get_plugin_manager,
    register_plugin,
    register_renderer,
    set_active_renderer,
)


# =============================================================================
# Custom Plugins
# =============================================================================


class EmojiHelpPlugin(HelpPlugin):
    """Add emoji icons to section headings."""

    name = "emoji-help"
    priority = 100  # Run after default formatting

    ICONS = {
        "Options": "⚙️ ",
        "Commands": "📁 ",
        "Arguments": "📥 ",
        "Environment Variables": "🌍 ",
        "Examples": "💡 ",
    }

    def process_heading(self, heading: str, ctx: HelpContext) -> str:
        icon = self.ICONS.get(heading, "📌 ")
        return f"{icon}{heading}"


class BoxedHelpPlugin(HelpPlugin):
    """Wrap help output in a decorative box."""

    name = "boxed-help"
    priority = 150  # Run last to wrap everything

    def __init__(self, style: str = "single", min_width: int = 70):
        self.style = style
        self.min_width = min_width
        # Box drawing characters
        if style == "double":
            self.tl, self.tr = "╔", "╗"
            self.bl, self.br = "╚", "╝"
            self.h, self.v = "═", "║"
        elif style == "rounded":
            self.tl, self.tr = "╭", "╮"
            self.bl, self.br = "╰", "╯"
            self.h, self.v = "─", "│"
        else:  # single
            self.tl, self.tr = "┌", "┐"
            self.bl, self.br = "└", "┘"
            self.h, self.v = "─", "│"

    def post_process(self, full_help: str, ctx: HelpContext) -> str:
        lines = full_help.rstrip().split("\n")

        # Calculate width: use the max of content width, min_width, or terminal width
        content_width = max(len(line) for line in lines)
        # Add padding (1 space on each side)
        inner_width = max(content_width + 2, self.min_width)

        result = []
        result.append(f"{self.tl}{self.h * inner_width}{self.tr}")

        for line in lines:
            # Pad line to fit box (1 space padding on left, rest on right)
            padded = f" {line}".ljust(inner_width)
            result.append(f"{self.v}{padded}{self.v}")

        result.append(f"{self.bl}{self.h * inner_width}{self.br}")
        return "\n".join(result)


class UppercaseHeadingsPlugin(HelpPlugin):
    """Convert all section headings to uppercase."""

    name = "uppercase-headings"
    priority = 50

    def process_heading(self, heading: str, ctx: HelpContext) -> str:
        return heading.upper()


class FooterPlugin(HelpPlugin):
    """Add a footer to help output."""

    name = "footer"
    priority = 120

    def __init__(self, text: str = "For more info, visit https://example.com"):
        self.footer_text = text

    def post_process(self, full_help: str, ctx: HelpContext) -> str:
        return f"{full_help}\n\n{self.footer_text}"


class OptionHighlightPlugin(HelpPlugin):
    """Highlight required options with a marker."""

    name = "option-highlight"
    priority = 80

    def process_option(
        self, name: str, help_text: str, ctx: HelpContext
    ) -> tuple[str, str]:
        if "[required]" in help_text.lower():
            return f"* {name}", help_text
        return name, help_text


# =============================================================================
# Custom Renderer
# =============================================================================


class SimpleMarkdownRenderer(HelpRenderer):
    """A simplified Markdown renderer for demo purposes."""

    name = "simple-markdown"

    def render(self, ctx: HelpContext) -> str:
        from click import Group

        cmd = ctx.command
        lines = []

        # Title
        name = ctx.click_ctx.info_name or "command"
        lines.append(f"# {name}")
        lines.append("")

        # Description
        if cmd.help:
            lines.append(cmd.help.strip())
            lines.append("")

        # Usage
        lines.append("## Usage")
        lines.append("")
        lines.append("```bash")
        lines.append(cmd.get_usage(ctx.click_ctx))
        lines.append("```")
        lines.append("")

        # Options
        options = [
            p
            for p in cmd.get_params(ctx.click_ctx)
            if hasattr(p, "opts") and p.opts
        ]
        if options:
            lines.append("## Options")
            lines.append("")
            for param in options:
                record = param.get_help_record(ctx.click_ctx)
                if record:
                    opt_str, help_str = record
                    lines.append(f"- **`{opt_str}`**: {help_str}")
            lines.append("")

        # Commands (for groups)
        if isinstance(cmd, Group):
            subcommands = []
            for sub_name in cmd.list_commands(ctx.click_ctx):
                subcmd = cmd.get_command(ctx.click_ctx, sub_name)
                if subcmd and not subcmd.hidden:
                    subcommands.append((sub_name, subcmd))

            if subcommands:
                lines.append("## Commands")
                lines.append("")
                for sub_name, subcmd in subcommands:
                    short_help = subcmd.get_short_help_str(limit=50)
                    lines.append(f"- **`{sub_name}`**: {short_help}")
                lines.append("")

        return "\n".join(lines)


# =============================================================================
# Demo CLI Application
# =============================================================================


def setup_help_format(fmt: str) -> None:
    """Configure help plugins based on format choice."""
    # Clear any active renderer first
    set_active_renderer(None)

    # Get the manager to check/modify plugins
    manager = get_plugin_manager()

    # Disable all custom plugins first
    for plugin in manager.list_plugins():
        if plugin.name in ["emoji-help", "boxed-help", "footer"]:
            plugin.enabled = False

    if fmt == "emoji":
        # Enable emoji plugin
        emoji_plugin = manager.get_plugin("emoji-help")
        if emoji_plugin:
            emoji_plugin.enabled = True

    elif fmt == "boxed":
        # Enable boxed plugin
        boxed_plugin = manager.get_plugin("boxed-help")
        if boxed_plugin:
            boxed_plugin.enabled = True

    elif fmt == "fancy":
        # Enable multiple plugins
        for name in ["emoji-help", "footer"]:
            plugin = manager.get_plugin(name)
            if plugin:
                plugin.enabled = True

    elif fmt == "markdown":
        # Use the markdown renderer
        set_active_renderer("simple-markdown")


# Register all plugins (disabled by default)
_emoji_plugin = EmojiHelpPlugin()
_emoji_plugin.enabled = False
register_plugin(_emoji_plugin)

_boxed_plugin = BoxedHelpPlugin(style="rounded", min_width=70)
_boxed_plugin.enabled = False
register_plugin(_boxed_plugin)

_footer_plugin = FooterPlugin(text="Documentation: https://click.palletsprojects.com")
_footer_plugin.enabled = False
register_plugin(_footer_plugin)

# Register the markdown renderer
register_renderer(SimpleMarkdownRenderer())


@click.group(cls=PluginAwareGroup)
@click.version_option("1.0.0")
def cli():
    """A demo CLI showcasing Click's help plugin system.

    This application demonstrates how to create custom help plugins
    that can transform --help output in various ways.

    Use 'demo <format>' to see different help styles in action.
    """
    pass


@cli.command(cls=PluginAwareCommand)
@click.argument(
    "format",
    type=click.Choice(["default", "emoji", "boxed", "fancy", "markdown"]),
)
@click.pass_context
def demo(ctx, format):
    """Show help in different formats.

    This command demonstrates various help output styles.
    Just run 'demo <format>' to see the styled help.

    \b
    Available formats:
      default   Standard Click help output
      emoji     Adds emoji icons to section headings
      boxed     Wraps help in a decorative Unicode box
      fancy     Combines emoji icons with a footer
      markdown  Outputs help in Markdown format
    """
    # Configure the format
    setup_help_format(format)

    # Get and display help for the main CLI
    help_text = ctx.parent.command.get_help(ctx.parent)
    click.echo(help_text)

    # Show what format was used
    click.echo()
    click.echo(f"[Displayed using '{format}' format]")


@cli.command(cls=PluginAwareCommand)
@click.option("--name", "-n", default="World", help="Name to greet.")
@click.option("--count", "-c", default=1, help="Number of greetings.")
@click.option("--excited", is_flag=True, help="Add excitement!")
def greet(name, count, excited):
    """Greet someone warmly.

    This command prints a friendly greeting message.
    You can customize the name and repeat the greeting.
    """
    punctuation = "!" if excited else "."
    for _ in range(count):
        click.echo(f"Hello, {name}{punctuation}")


@cli.command(cls=PluginAwareCommand)
@click.argument("x", type=float)
@click.argument("y", type=float)
@click.option(
    "--operation",
    "-o",
    type=click.Choice(["add", "sub", "mul", "div"]),
    default="add",
    help="Mathematical operation to perform.",
)
def calc(x, y, operation):
    """Perform basic calculations.

    Takes two numbers X and Y and performs the specified operation.
    """
    ops = {
        "add": lambda a, b: a + b,
        "sub": lambda a, b: a - b,
        "mul": lambda a, b: a * b,
        "div": lambda a, b: a / b if b != 0 else float("inf"),
    }
    result = ops[operation](x, y)
    click.echo(f"{x} {operation} {y} = {result}")


@cli.command(cls=PluginAwareCommand)
@click.option("--verbose", "-v", is_flag=True, help="Show detailed information.")
def info(verbose):
    """Display help plugin system information.

    Shows information about the current environment and
    registered help plugins.
    """
    manager = get_plugin_manager()

    click.echo("Help Plugin System Info")
    click.echo("=" * 40)

    click.echo("\nRegistered Plugins:")
    for plugin in manager.list_plugins():
        status = "enabled" if plugin.enabled else "disabled"
        click.echo(f"  - {plugin.name} (priority: {plugin.priority}, {status})")

    if verbose:
        click.echo("\nRegistered Renderers:")
        for name in ["simple-markdown"]:
            renderer = manager.get_renderer(name)
            if renderer:
                click.echo(f"  - {renderer.name}")

        active = manager.get_active_renderer()
        if active:
            click.echo(f"\nActive Renderer: {active.name}")
        else:
            click.echo("\nActive Renderer: (default text)")


if __name__ == "__main__":
    cli()

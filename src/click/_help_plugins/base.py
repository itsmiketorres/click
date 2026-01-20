"""
Base classes and data structures for the help plugin system.
"""

from __future__ import annotations

import abc
import typing as t
from dataclasses import dataclass
from dataclasses import field
from enum import Enum
from enum import auto

if t.TYPE_CHECKING:
    from ..core import Command
    from ..core import Context
    from ..formatting import HelpFormatter


class HelpComponent(Enum):
    """Enumeration of help page components that can be customized."""

    USAGE = auto()
    """The usage line: "Usage: prog [OPTIONS] COMMAND" """

    DESCRIPTION = auto()
    """The command's help text/docstring"""

    OPTIONS = auto()
    """The options section"""

    OPTION_ITEM = auto()
    """Individual option entry"""

    ARGUMENTS = auto()
    """The arguments section"""

    ARGUMENT_ITEM = auto()
    """Individual argument entry"""

    COMMANDS = auto()
    """The commands section (for groups)"""

    COMMAND_ITEM = auto()
    """Individual command entry"""

    EPILOG = auto()
    """The epilog text at the end"""

    HEADING = auto()
    """Section headings like "Options:", "Commands:" """

    FULL_HELP = auto()
    """The complete help output (post-processing)"""


@dataclass
class HelpSection:
    """Represents a section of help output with metadata.

    This is the primary data structure passed through the plugin pipeline,
    allowing plugins to inspect and modify help content with full context.
    """

    component: HelpComponent
    """What type of help component this section represents"""

    content: str
    """The actual text content"""

    name: str = ""
    """Optional name (e.g., option name, command name)"""

    metadata: dict[str, t.Any] = field(default_factory=dict)
    """Arbitrary metadata plugins can use to communicate"""

    children: list[HelpSection] = field(default_factory=list)
    """Child sections (e.g., individual options within OPTIONS)"""


@dataclass
class HelpContext:
    """Context object passed to plugins during help generation.

    Provides access to the command, Click context, and configuration
    that plugins may need to make formatting decisions.
    """

    command: Command
    """The command being documented"""

    click_ctx: Context
    """The Click context object"""

    formatter: HelpFormatter
    """The formatter being used"""

    terminal_width: int
    """Current terminal width"""

    color: bool | None
    """Whether color output is enabled"""

    plugin_data: dict[str, t.Any] = field(default_factory=dict)
    """Shared data plugins can use to communicate with each other"""


class HelpPlugin(abc.ABC):
    """Base class for help customization plugins.

    Plugins can override any of the processing methods to customize
    specific components of help output. Methods return the modified
    content, allowing multiple plugins to be chained together.

    Example::

        class EmojiPlugin(HelpPlugin):
            name = "emoji-headers"
            priority = 100  # Run after default processing

            def process_heading(self, heading: str, ctx: HelpContext) -> str:
                icons = {"Options": "gear", "Commands": "folder"}
                icon = icons.get(heading, "book")
                return f":{icon}: {heading}"
    """

    name: str = "unnamed-plugin"
    """Unique identifier for this plugin"""

    priority: int = 50
    """Processing order (lower = earlier). Default plugins use 0-10."""

    enabled: bool = True
    """Whether this plugin is currently active"""

    def activate(self, ctx: HelpContext) -> None:
        """Called when help generation begins.

        Use this to initialize any state your plugin needs.
        """
        pass

    def deactivate(self, ctx: HelpContext) -> None:
        """Called when help generation completes.

        Use this to clean up any resources.
        """
        pass

    def process_usage(self, usage: str, ctx: HelpContext) -> str:
        """Process the usage line.

        :param usage: The formatted usage string (e.g., "Usage: prog [OPTIONS]")
        :param ctx: The help context
        :returns: Modified usage string
        """
        return usage

    def process_description(self, description: str, ctx: HelpContext) -> str:
        """Process the command description/help text.

        :param description: The command's docstring/help text
        :param ctx: The help context
        :returns: Modified description
        """
        return description

    def process_heading(self, heading: str, ctx: HelpContext) -> str:
        """Process a section heading (e.g., "Options:", "Commands:").

        :param heading: The heading text without the colon
        :param ctx: The help context
        :returns: Modified heading
        """
        return heading

    def process_option(
        self, name: str, help_text: str, ctx: HelpContext
    ) -> tuple[str, str]:
        """Process an individual option entry.

        :param name: The option string (e.g., "-v, --verbose")
        :param help_text: The option's help text
        :param ctx: The help context
        :returns: Tuple of (modified_name, modified_help_text)
        """
        return name, help_text

    def process_command(
        self, name: str, help_text: str, ctx: HelpContext
    ) -> tuple[str, str]:
        """Process an individual command entry (for groups).

        :param name: The command name
        :param help_text: The command's short help text
        :param ctx: The help context
        :returns: Tuple of (modified_name, modified_help_text)
        """
        return name, help_text

    def process_argument(
        self, name: str, help_text: str, ctx: HelpContext
    ) -> tuple[str, str]:
        """Process an individual argument entry.

        :param name: The argument metavar
        :param help_text: The argument's help text (if any)
        :param ctx: The help context
        :returns: Tuple of (modified_name, modified_help_text)
        """
        return name, help_text

    def process_epilog(self, epilog: str, ctx: HelpContext) -> str:
        """Process the epilog text.

        :param epilog: The epilog content
        :param ctx: The help context
        :returns: Modified epilog
        """
        return epilog

    def process_section(self, section: HelpSection, ctx: HelpContext) -> HelpSection:
        """Process a complete section with full metadata.

        This is a more powerful alternative to the component-specific methods,
        providing access to the full HelpSection structure.

        :param section: The section to process
        :param ctx: The help context
        :returns: Modified section
        """
        return section

    def post_process(self, full_help: str, ctx: HelpContext) -> str:
        """Final processing of the complete help output.

        Called after all sections are assembled. Use this for global
        transformations like adding borders, converting to different
        formats, or applying consistent styling.

        :param full_help: The complete help text
        :param ctx: The help context
        :returns: Modified help text
        """
        return full_help


class HelpRenderer(abc.ABC):
    """Abstract base class for complete help rendering replacements.

    While plugins modify the default text output, renderers can completely
    replace how help is generated. Use this for alternative output formats
    like Markdown, HTML, man pages, or rich terminal UIs.

    Example::

        class MarkdownRenderer(HelpRenderer):
            name = "markdown"

            def render(self, ctx: HelpContext) -> str:
                cmd = ctx.command
                lines = [
                    f"# {ctx.click_ctx.info_name}",
                    "",
                    cmd.help or "",
                    "",
                    "## Usage",
                    f"```",
                    f"{ctx.click_ctx.command_path} [OPTIONS]",
                    f"```",
                    "",
                ]
                # ... format options, commands, etc.
                return "\\n".join(lines)
    """

    name: str = "unnamed-renderer"
    """Unique identifier for this renderer"""

    @abc.abstractmethod
    def render(self, ctx: HelpContext) -> str:
        """Generate complete help output.

        :param ctx: The help context with command and configuration
        :returns: Complete formatted help string
        """
        raise NotImplementedError

    def supports_command(self, command: Command) -> bool:
        """Check if this renderer supports the given command type.

        Override to restrict renderer to specific command types.

        :param command: The command to check
        :returns: True if this renderer can handle the command
        """
        return True

"""
Integration classes for using the help plugin system with Click commands.
"""

from __future__ import annotations

import typing as t

from .base import HelpContext
from .manager import get_plugin_manager
from .utils import make_help_context
from .utils import PluginAwareHelpFormatter

if t.TYPE_CHECKING:
    from ..core import Context


class PluginAwareCommandMixin:
    """Mixin that adds plugin system integration to Command classes.

    This mixin overrides the help generation methods to use the plugin
    system. It can be mixed into Command, Group, or custom command classes.

    Example::

        class MyCommand(PluginAwareCommandMixin, click.Command):
            pass

        @click.command(cls=MyCommand)
        def cli():
            '''My command'''
            pass
    """

    def get_help(self, ctx: Context) -> str:
        """Generate help with plugin system integration.

        If an active renderer is set, uses that renderer instead of
        the default text formatting. Otherwise, uses the plugin-aware
        formatter for standard help generation.
        """
        manager = get_plugin_manager()
        formatter = ctx.make_formatter()

        # Create help context for plugins
        help_ctx = make_help_context(self, ctx, formatter)  # type: ignore[arg-type]

        # Check for active renderer
        renderer = manager.get_active_renderer()
        if renderer is not None and renderer.supports_command(self):  # type: ignore[arg-type]
            manager._emit_hook("before_help", help_ctx)
            result = renderer.render(help_ctx)
            manager._emit_hook("after_help", help_ctx)
            return result

        # Use plugin-aware formatter
        with manager._plugin_context(help_ctx):
            manager._emit_hook("before_help", help_ctx)
            plugin_formatter = PluginAwareHelpFormatter(formatter, help_ctx, manager)
            self._format_help_with_plugins(ctx, plugin_formatter, help_ctx)
            result = plugin_formatter.getvalue().rstrip("\n")
            manager._emit_hook("after_help", help_ctx)
            return result

    def _format_help_with_plugins(
        self,
        ctx: Context,
        formatter: PluginAwareHelpFormatter,
        help_ctx: HelpContext,
    ) -> None:
        """Format help using plugin-aware formatter.

        Override this method to customize how help is formatted while
        still using the plugin system.
        """
        # Use parent's format_help but with our plugin-aware formatter
        # We need to call the format methods that write to the formatter
        self.format_usage(ctx, formatter)  # type: ignore[arg-type]
        self.format_help_text(ctx, formatter)  # type: ignore[arg-type]
        self.format_options(ctx, formatter)  # type: ignore[arg-type]
        self.format_epilog(ctx, formatter)  # type: ignore[arg-type]


class PluginAwareCommand(PluginAwareCommandMixin):
    """A Command subclass with full plugin system integration.

    This is a convenience class that combines Command with the plugin
    mixin. Use it as the `cls` argument to @click.command() or create
    commands directly.

    Example::

        @click.command(cls=PluginAwareCommand)
        @click.option('--name', help='Your name')
        def greet(name):
            '''Greet someone.'''
            click.echo(f'Hello, {name}!')

    Or with inheritance::

        class MyCommand(PluginAwareCommand):
            def format_help_text(self, ctx, formatter):
                # Custom help text formatting
                super().format_help_text(ctx, formatter)
    """

    # Bases are set up dynamically by _setup_plugin_aware_classes()
    pass


class PluginAwareGroup(PluginAwareCommandMixin):
    """A Group subclass with full plugin system integration.

    This is a convenience class that combines Group with the plugin
    mixin. Use it as the `cls` argument to @click.group().

    Example::

        @click.group(cls=PluginAwareGroup)
        def cli():
            '''My CLI application.'''
            pass

        @cli.command()
        def subcommand():
            '''A subcommand.'''
            pass
    """

    # Bases are set up dynamically by _setup_plugin_aware_classes()
    pass


def _setup_plugin_aware_classes() -> None:
    """Set up the plugin-aware command classes.

    This is called at module load time to properly set up inheritance
    without circular import issues.
    """
    from ..core import Command as BaseCommand
    from ..core import Group as BaseGroup

    # Update class bases dynamically
    PluginAwareCommand.__bases__ = (PluginAwareCommandMixin, BaseCommand)
    PluginAwareGroup.__bases__ = (PluginAwareCommandMixin, BaseGroup)


# Initialize at import time
_setup_plugin_aware_classes()


def with_help_plugins(
    command: t.Callable[..., t.Any] | None = None,
) -> t.Any:
    """Decorator that enables the plugin system for a command.

    This decorator wraps the command's get_help method to use the
    plugin system. Use it when you can't change the command class.

    Example::

        @with_help_plugins
        @click.command()
        def cli():
            '''My command.'''
            pass

    Or with groups::

        @with_help_plugins
        @click.group()
        def cli():
            '''My CLI.'''
            pass

    Note: For new code, prefer using `cls=PluginAwareCommand` or
    `cls=PluginAwareGroup` instead of this decorator.
    """
    from ..core import Command as BaseCommand
    from ..core import Context

    def decorator(cmd: BaseCommand) -> BaseCommand:
        original_get_help = cmd.get_help

        def patched_get_help(ctx: Context) -> str:
            manager = get_plugin_manager()
            formatter = ctx.make_formatter()
            help_ctx = make_help_context(cmd, ctx, formatter)

            # Check for active renderer
            renderer = manager.get_active_renderer()
            if renderer is not None and renderer.supports_command(cmd):
                manager._emit_hook("before_help", help_ctx)
                result = renderer.render(help_ctx)
                manager._emit_hook("after_help", help_ctx)
                return result

            # Use plugin-aware formatting
            with manager._plugin_context(help_ctx):
                manager._emit_hook("before_help", help_ctx)

                # Get original help
                original_help = original_get_help(ctx)

                # Apply post-processing plugins
                result = manager.post_process(original_help, help_ctx)

                manager._emit_hook("after_help", help_ctx)
                return result

        cmd.get_help = patched_get_help  # type: ignore[method-assign]
        return cmd

    if command is not None:
        return decorator(command)
    return decorator

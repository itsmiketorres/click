"""
Click Help Plugin System

This module provides a low-level, extensible plugin architecture for customizing
Click's --help output. It allows community developers to create plugins that can
transform, theme, and completely reimagine help page presentation.

Example usage::

    from click.help_plugins import HelpPlugin, register_plugin

    class ColorPlugin(HelpPlugin):
        name = "color-theme"

        def process_heading(self, heading: str, context: HelpContext) -> str:
            return f"\\033[1;36m{heading}\\033[0m"  # Cyan bold

    register_plugin(ColorPlugin())

The plugin system supports:
- Multiple plugins with priority ordering
- Component-level customization (headings, options, usage, etc.)
- Complete renderer replacement for alternative output formats
- Middleware-style processing pipelines

This module re-exports all public APIs from the internal _help_plugins package.
For implementation details, see the submodules:
- _help_plugins.base: Core classes (HelpPlugin, HelpRenderer, etc.)
- _help_plugins.manager: Plugin registration and management
- _help_plugins.builtin_plugins: ColorHelpPlugin, CompactHelpPlugin
- _help_plugins.builtin_renderers: MarkdownHelpRenderer, ManPageRenderer
- _help_plugins.integration: PluginAwareCommand, with_help_plugins
- _help_plugins.utils: Helper functions and PluginAwareHelpFormatter
"""

from __future__ import annotations

# Re-export everything from the internal package
from ._help_plugins import ColorHelpPlugin
from ._help_plugins import CompactHelpPlugin
from ._help_plugins import get_plugin_manager
from ._help_plugins import HelpComponent
from ._help_plugins import HelpContext
from ._help_plugins import HelpPlugin
from ._help_plugins import HelpPluginManager
from ._help_plugins import HelpRenderer
from ._help_plugins import HelpSection
from ._help_plugins import load_plugins_from_entry_points
from ._help_plugins import load_renderers_from_entry_points
from ._help_plugins import make_help_context
from ._help_plugins import ManPageRenderer
from ._help_plugins import MarkdownHelpRenderer
from ._help_plugins import PluginAwareCommand
from ._help_plugins import PluginAwareCommandMixin
from ._help_plugins import PluginAwareGroup
from ._help_plugins import PluginAwareHelpFormatter
from ._help_plugins import register_plugin
from ._help_plugins import register_renderer
from ._help_plugins import set_active_renderer
from ._help_plugins import unregister_plugin
from ._help_plugins import with_help_plugins

__all__ = [
    # Base classes
    "HelpComponent",
    "HelpContext",
    "HelpPlugin",
    "HelpRenderer",
    "HelpSection",
    # Manager
    "HelpPluginManager",
    "get_plugin_manager",
    "register_plugin",
    "unregister_plugin",
    "register_renderer",
    "set_active_renderer",
    "load_plugins_from_entry_points",
    "load_renderers_from_entry_points",
    # Built-in plugins
    "ColorHelpPlugin",
    "CompactHelpPlugin",
    # Built-in renderers
    "MarkdownHelpRenderer",
    "ManPageRenderer",
    # Integration
    "PluginAwareCommand",
    "PluginAwareCommandMixin",
    "PluginAwareGroup",
    "PluginAwareHelpFormatter",
    "with_help_plugins",
    # Utils
    "make_help_context",
]

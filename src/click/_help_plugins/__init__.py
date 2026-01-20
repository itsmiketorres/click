"""
Click Help Plugin System - Internal Package

This package contains the modular components of Click's help plugin system.
Users should import from `click.help_plugins` or directly from `click`.
"""

from .base import HelpComponent
from .base import HelpContext
from .base import HelpPlugin
from .base import HelpRenderer
from .base import HelpSection
from .builtin_plugins import ColorHelpPlugin
from .builtin_plugins import CompactHelpPlugin
from .builtin_renderers import ManPageRenderer
from .builtin_renderers import MarkdownHelpRenderer
from .integration import PluginAwareCommand
from .integration import PluginAwareCommandMixin
from .integration import PluginAwareGroup
from .integration import with_help_plugins
from .manager import get_plugin_manager
from .manager import HelpPluginManager
from .manager import load_plugins_from_entry_points
from .manager import load_renderers_from_entry_points
from .manager import register_plugin
from .manager import register_renderer
from .manager import set_active_renderer
from .manager import unregister_plugin
from .utils import make_help_context
from .utils import PluginAwareHelpFormatter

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

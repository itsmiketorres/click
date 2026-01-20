"""
Help Plugin Manager - central registry for plugins and renderers.
"""

from __future__ import annotations

import collections.abc as cabc
import typing as t
from contextlib import contextmanager

from .base import HelpContext
from .base import HelpPlugin
from .base import HelpRenderer
from .base import HelpSection


class HelpPluginManager:
    """Manages registered help plugins and coordinates help generation.

    This is the central registry for all help plugins and renderers.
    It handles plugin ordering, lifecycle, and processing pipelines.
    """

    def __init__(self) -> None:
        self._plugins: list[HelpPlugin] = []
        self._renderers: dict[str, HelpRenderer] = {}
        self._active_renderer: str | None = None
        self._hooks: dict[str, list[t.Callable[..., t.Any]]] = {}

    def register_plugin(self, plugin: HelpPlugin) -> None:
        """Register a help plugin.

        Plugins are sorted by priority after registration.

        :param plugin: The plugin to register
        """
        # Remove existing plugin with same name
        self._plugins = [p for p in self._plugins if p.name != plugin.name]
        self._plugins.append(plugin)
        self._plugins.sort(key=lambda p: p.priority)

    def unregister_plugin(self, name: str) -> HelpPlugin | None:
        """Remove a plugin by name.

        :param name: The plugin name
        :returns: The removed plugin, or None if not found
        """
        for i, plugin in enumerate(self._plugins):
            if plugin.name == name:
                return self._plugins.pop(i)
        return None

    def get_plugin(self, name: str) -> HelpPlugin | None:
        """Get a plugin by name.

        :param name: The plugin name
        :returns: The plugin, or None if not found
        """
        for plugin in self._plugins:
            if plugin.name == name:
                return plugin
        return None

    def list_plugins(self) -> list[HelpPlugin]:
        """Get all registered plugins in priority order.

        :returns: List of plugins
        """
        return list(self._plugins)

    def register_renderer(self, renderer: HelpRenderer) -> None:
        """Register a help renderer.

        :param renderer: The renderer to register
        """
        self._renderers[renderer.name] = renderer

    def unregister_renderer(self, name: str) -> HelpRenderer | None:
        """Remove a renderer by name.

        :param name: The renderer name
        :returns: The removed renderer, or None if not found
        """
        return self._renderers.pop(name, None)

    def get_renderer(self, name: str) -> HelpRenderer | None:
        """Get a renderer by name.

        :param name: The renderer name
        :returns: The renderer, or None if not found
        """
        return self._renderers.get(name)

    def set_active_renderer(self, name: str | None) -> None:
        """Set the active renderer by name.

        :param name: Renderer name, or None to use default text rendering
        :raises ValueError: If renderer name is not registered
        """
        if name is not None and name not in self._renderers:
            raise ValueError(f"Unknown renderer: {name!r}")
        self._active_renderer = name

    def get_active_renderer(self) -> HelpRenderer | None:
        """Get the currently active renderer.

        :returns: The active renderer, or None for default text rendering
        """
        if self._active_renderer is None:
            return None
        return self._renderers.get(self._active_renderer)

    def register_hook(
        self, event: str, callback: t.Callable[..., t.Any]
    ) -> t.Callable[[], None]:
        """Register a hook callback for an event.

        Events:
        - "before_help": Called before help generation starts
        - "after_help": Called after help generation completes
        - "before_section": Called before each section is processed
        - "after_section": Called after each section is processed

        :param event: The event name
        :param callback: The callback function
        :returns: Unregister function
        """
        if event not in self._hooks:
            self._hooks[event] = []
        self._hooks[event].append(callback)

        def unregister() -> None:
            if callback in self._hooks.get(event, []):
                self._hooks[event].remove(callback)

        return unregister

    def _emit_hook(self, event: str, *args: t.Any, **kwargs: t.Any) -> None:
        """Emit a hook event to all registered callbacks."""
        for callback in self._hooks.get(event, []):
            callback(*args, **kwargs)

    @contextmanager
    def _plugin_context(self, ctx: HelpContext) -> cabc.Iterator[list[HelpPlugin]]:
        """Context manager for plugin lifecycle.

        Activates plugins at start, deactivates at end.
        """
        active_plugins = [p for p in self._plugins if p.enabled]

        for plugin in active_plugins:
            plugin.activate(ctx)

        try:
            yield active_plugins
        finally:
            for plugin in reversed(active_plugins):
                plugin.deactivate(ctx)

    def process_usage(self, usage: str, ctx: HelpContext) -> str:
        """Process usage line through all plugins."""
        for plugin in self._plugins:
            if plugin.enabled:
                usage = plugin.process_usage(usage, ctx)
        return usage

    def process_description(self, description: str, ctx: HelpContext) -> str:
        """Process description through all plugins."""
        for plugin in self._plugins:
            if plugin.enabled:
                description = plugin.process_description(description, ctx)
        return description

    def process_heading(self, heading: str, ctx: HelpContext) -> str:
        """Process heading through all plugins."""
        for plugin in self._plugins:
            if plugin.enabled:
                heading = plugin.process_heading(heading, ctx)
        return heading

    def process_option(
        self, name: str, help_text: str, ctx: HelpContext
    ) -> tuple[str, str]:
        """Process option through all plugins."""
        for plugin in self._plugins:
            if plugin.enabled:
                name, help_text = plugin.process_option(name, help_text, ctx)
        return name, help_text

    def process_command(
        self, name: str, help_text: str, ctx: HelpContext
    ) -> tuple[str, str]:
        """Process command through all plugins."""
        for plugin in self._plugins:
            if plugin.enabled:
                name, help_text = plugin.process_command(name, help_text, ctx)
        return name, help_text

    def process_argument(
        self, name: str, help_text: str, ctx: HelpContext
    ) -> tuple[str, str]:
        """Process argument through all plugins."""
        for plugin in self._plugins:
            if plugin.enabled:
                name, help_text = plugin.process_argument(name, help_text, ctx)
        return name, help_text

    def process_epilog(self, epilog: str, ctx: HelpContext) -> str:
        """Process epilog through all plugins."""
        for plugin in self._plugins:
            if plugin.enabled:
                epilog = plugin.process_epilog(epilog, ctx)
        return epilog

    def process_section(self, section: HelpSection, ctx: HelpContext) -> HelpSection:
        """Process section through all plugins."""
        self._emit_hook("before_section", section, ctx)
        for plugin in self._plugins:
            if plugin.enabled:
                section = plugin.process_section(section, ctx)
        self._emit_hook("after_section", section, ctx)
        return section

    def post_process(self, full_help: str, ctx: HelpContext) -> str:
        """Post-process complete help through all plugins."""
        for plugin in self._plugins:
            if plugin.enabled:
                full_help = plugin.post_process(full_help, ctx)
        return full_help


# Global plugin manager instance
_plugin_manager = HelpPluginManager()


def get_plugin_manager() -> HelpPluginManager:
    """Get the global help plugin manager.

    :returns: The global HelpPluginManager instance
    """
    return _plugin_manager


def register_plugin(plugin: HelpPlugin) -> None:
    """Register a plugin with the global manager.

    Convenience function for `get_plugin_manager().register_plugin(plugin)`.

    :param plugin: The plugin to register
    """
    _plugin_manager.register_plugin(plugin)


def unregister_plugin(name: str) -> HelpPlugin | None:
    """Unregister a plugin from the global manager.

    :param name: The plugin name
    :returns: The removed plugin, or None if not found
    """
    return _plugin_manager.unregister_plugin(name)


def register_renderer(renderer: HelpRenderer) -> None:
    """Register a renderer with the global manager.

    :param renderer: The renderer to register
    """
    _plugin_manager.register_renderer(renderer)


def set_active_renderer(name: str | None) -> None:
    """Set the active renderer.

    :param name: Renderer name, or None for default text rendering
    """
    _plugin_manager.set_active_renderer(name)


def load_plugins_from_entry_points(group: str = "click.help_plugins") -> list[str]:
    """Load and register plugins from setuptools entry points.

    This allows plugin packages to register themselves automatically
    when installed. Plugins should be registered under the specified
    entry point group.

    Example pyproject.toml for a plugin package::

        [project.entry-points."click.help_plugins"]
        my-plugin = "my_plugin:MyHelpPlugin"

    The entry point should point to a HelpPlugin class. An instance
    will be created and registered automatically.

    :param group: The entry point group name
    :returns: List of loaded plugin names
    """
    import importlib.metadata

    loaded: list[str] = []

    try:
        eps = importlib.metadata.entry_points(group=group)
    except TypeError:
        # Python < 3.10 compatibility
        all_eps = importlib.metadata.entry_points()
        eps = all_eps.get(group, [])

    for ep in eps:
        try:
            plugin_class = ep.load()
            if isinstance(plugin_class, type) and issubclass(plugin_class, HelpPlugin):
                plugin = plugin_class()
                register_plugin(plugin)
                loaded.append(plugin.name)
            elif isinstance(plugin_class, HelpPlugin):
                register_plugin(plugin_class)
                loaded.append(plugin_class.name)
        except Exception as e:
            import warnings

            warnings.warn(f"Failed to load help plugin {ep.name}: {e}")

    return loaded


def load_renderers_from_entry_points(
    group: str = "click.help_renderers",
) -> list[str]:
    """Load and register renderers from setuptools entry points.

    Similar to load_plugins_from_entry_points but for renderers.

    Example pyproject.toml::

        [project.entry-points."click.help_renderers"]
        html = "my_package:HtmlHelpRenderer"

    :param group: The entry point group name
    :returns: List of loaded renderer names
    """
    import importlib.metadata

    loaded: list[str] = []

    try:
        eps = importlib.metadata.entry_points(group=group)
    except TypeError:
        all_eps = importlib.metadata.entry_points()
        eps = all_eps.get(group, [])

    for ep in eps:
        try:
            renderer_class = ep.load()
            if isinstance(renderer_class, type) and issubclass(
                renderer_class, HelpRenderer
            ):
                renderer = renderer_class()
                register_renderer(renderer)
                loaded.append(renderer.name)
            elif isinstance(renderer_class, HelpRenderer):
                register_renderer(renderer_class)
                loaded.append(renderer_class.name)
        except Exception as e:
            import warnings

            warnings.warn(f"Failed to load help renderer {ep.name}: {e}")

    return loaded

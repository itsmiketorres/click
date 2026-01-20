"""Tests for the help plugin system."""

import click
from click.help_plugins import (
    ColorHelpPlugin,
    CompactHelpPlugin,
    HelpComponent,
    HelpContext,
    HelpPlugin,
    HelpPluginManager,
    HelpRenderer,
    HelpSection,
    ManPageRenderer,
    MarkdownHelpRenderer,
    PluginAwareCommand,
    PluginAwareGroup,
    get_plugin_manager,
    make_help_context,
    register_plugin,
    register_renderer,
    set_active_renderer,
    unregister_plugin,
    with_help_plugins,
)


class TestHelpPluginManager:
    """Tests for HelpPluginManager."""

    def test_register_and_unregister_plugin(self):
        manager = HelpPluginManager()

        class TestPlugin(HelpPlugin):
            name = "test-plugin"

        plugin = TestPlugin()
        manager.register_plugin(plugin)

        assert manager.get_plugin("test-plugin") is plugin
        assert len(manager.list_plugins()) == 1

        removed = manager.unregister_plugin("test-plugin")
        assert removed is plugin
        assert manager.get_plugin("test-plugin") is None

    def test_plugin_priority_ordering(self):
        manager = HelpPluginManager()

        class LowPriority(HelpPlugin):
            name = "low"
            priority = 100

        class HighPriority(HelpPlugin):
            name = "high"
            priority = 10

        class MediumPriority(HelpPlugin):
            name = "medium"
            priority = 50

        manager.register_plugin(LowPriority())
        manager.register_plugin(HighPriority())
        manager.register_plugin(MediumPriority())

        plugins = manager.list_plugins()
        assert [p.name for p in plugins] == ["high", "medium", "low"]

    def test_plugin_replaces_same_name(self):
        manager = HelpPluginManager()

        class Plugin1(HelpPlugin):
            name = "test"
            priority = 10

        class Plugin2(HelpPlugin):
            name = "test"
            priority = 20

        manager.register_plugin(Plugin1())
        manager.register_plugin(Plugin2())

        assert len(manager.list_plugins()) == 1
        assert manager.get_plugin("test").priority == 20

    def test_register_and_unregister_renderer(self):
        manager = HelpPluginManager()

        class TestRenderer(HelpRenderer):
            name = "test-renderer"

            def render(self, ctx):
                return "test output"

        renderer = TestRenderer()
        manager.register_renderer(renderer)

        assert manager.get_renderer("test-renderer") is renderer

        removed = manager.unregister_renderer("test-renderer")
        assert removed is renderer
        assert manager.get_renderer("test-renderer") is None

    def test_set_active_renderer(self):
        manager = HelpPluginManager()

        class TestRenderer(HelpRenderer):
            name = "test"

            def render(self, ctx):
                return "test"

        manager.register_renderer(TestRenderer())
        manager.set_active_renderer("test")
        assert manager.get_active_renderer() is not None

        manager.set_active_renderer(None)
        assert manager.get_active_renderer() is None

    def test_set_active_renderer_unknown_raises(self):
        manager = HelpPluginManager()
        try:
            manager.set_active_renderer("unknown")
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Unknown renderer" in str(e)


class TestHelpPlugin:
    """Tests for HelpPlugin processing methods."""

    def test_plugin_process_methods_chain(self, runner):
        class UppercasePlugin(HelpPlugin):
            name = "uppercase"
            priority = 50

            def process_heading(self, heading, ctx):
                return heading.upper()

        class PrefixPlugin(HelpPlugin):
            name = "prefix"
            priority = 60  # Runs after uppercase

            def process_heading(self, heading, ctx):
                return f">>> {heading}"

        manager = HelpPluginManager()
        manager.register_plugin(UppercasePlugin())
        manager.register_plugin(PrefixPlugin())

        # Create a mock context
        @click.command()
        def cli():
            pass

        ctx = click.Context(cli)
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(cli, ctx, formatter)

        result = manager.process_heading("Options", help_ctx)
        assert result == ">>> OPTIONS"

    def test_plugin_can_be_disabled(self, runner):
        class TestPlugin(HelpPlugin):
            name = "test"

            def process_heading(self, heading, ctx):
                return f"[{heading}]"

        manager = HelpPluginManager()
        plugin = TestPlugin()
        plugin.enabled = False
        manager.register_plugin(plugin)

        @click.command()
        def cli():
            pass

        ctx = click.Context(cli)
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(cli, ctx, formatter)

        result = manager.process_heading("Options", help_ctx)
        # Should be unchanged because plugin is disabled
        assert result == "Options"

    def test_post_process_full_help(self, runner):
        class FooterPlugin(HelpPlugin):
            name = "footer"

            def post_process(self, full_help, ctx):
                return f"{full_help}\n\n---\nPowered by Click"

        manager = HelpPluginManager()
        manager.register_plugin(FooterPlugin())

        @click.command()
        def cli():
            pass

        ctx = click.Context(cli)
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(cli, ctx, formatter)

        result = manager.post_process("Usage: cli\n\nOptions:", help_ctx)
        assert "---\nPowered by Click" in result


class TestBuiltInPlugins:
    """Tests for built-in plugin implementations."""

    def test_color_help_plugin_usage(self, runner):
        plugin = ColorHelpPlugin()

        @click.command()
        def cli():
            pass

        ctx = click.Context(cli)
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(cli, ctx, formatter)
        help_ctx.color = True

        usage = "Usage: cli [OPTIONS]"
        result = plugin.process_usage(usage, help_ctx)
        # Should contain ANSI escape codes
        assert "\033[" in result

    def test_color_help_plugin_disabled_when_no_color(self, runner):
        plugin = ColorHelpPlugin()

        @click.command()
        def cli():
            pass

        ctx = click.Context(cli)
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(cli, ctx, formatter)
        help_ctx.color = False

        usage = "Usage: cli [OPTIONS]"
        result = plugin.process_usage(usage, help_ctx)
        # Should not contain ANSI escape codes
        assert "\033[" not in result

    def test_compact_help_plugin(self, runner):
        plugin = CompactHelpPlugin()

        @click.command()
        def cli():
            pass

        ctx = click.Context(cli)
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(cli, ctx, formatter)

        help_text = "Line 1\n\n\n\nLine 2"
        result = plugin.post_process(help_text, help_ctx)
        assert "\n\n\n" not in result
        assert "Line 1\n\nLine 2" == result


class TestHelpRenderers:
    """Tests for help renderers."""

    def test_markdown_renderer(self, runner):
        @click.command()
        @click.option("--name", help="Your name")
        def hello():
            """Say hello."""
            pass

        ctx = click.Context(hello, info_name="hello")
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(hello, ctx, formatter)

        renderer = MarkdownHelpRenderer()
        result = renderer.render(help_ctx)

        assert "# hello" in result
        assert "## Usage" in result
        assert "## Options" in result
        assert "`--name`" in result or "--name" in result
        assert "Say hello." in result

    def test_markdown_renderer_with_group(self, runner):
        @click.group()
        def cli():
            """My CLI."""
            pass

        @cli.command()
        def sub():
            """A subcommand."""
            pass

        ctx = click.Context(cli, info_name="cli")
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(cli, ctx, formatter)

        renderer = MarkdownHelpRenderer()
        result = renderer.render(help_ctx)

        assert "# cli" in result
        assert "## Commands" in result
        assert "`sub`" in result or "sub" in result

    def test_man_page_renderer(self, runner):
        @click.command()
        @click.option("--verbose", "-v", help="Be verbose")
        def mytool():
            """My awesome tool."""
            pass

        ctx = click.Context(mytool, info_name="mytool")
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(mytool, ctx, formatter)

        renderer = ManPageRenderer()
        result = renderer.render(help_ctx)

        assert '.TH "MYTOOL"' in result
        assert ".SH NAME" in result
        assert ".SH SYNOPSIS" in result
        assert ".SH OPTIONS" in result


class TestPluginAwareCommand:
    """Tests for PluginAwareCommand and PluginAwareGroup."""

    def test_plugin_aware_command_uses_plugins(self, runner):
        # Register a test plugin
        class TestPlugin(HelpPlugin):
            name = "test-marker"

            def post_process(self, full_help, ctx):
                return f"[PLUGIN-PROCESSED]\n{full_help}"

        original_plugins = get_plugin_manager().list_plugins().copy()
        register_plugin(TestPlugin())

        try:
            @click.command(cls=PluginAwareCommand)
            def cli():
                """Test command."""
                pass

            result = runner.invoke(cli, ["--help"])
            assert "[PLUGIN-PROCESSED]" in result.output
        finally:
            unregister_plugin("test-marker")
            # Restore original plugins
            for p in original_plugins:
                register_plugin(p)

    def test_plugin_aware_group_uses_plugins(self, runner):
        class TestPlugin(HelpPlugin):
            name = "test-marker"

            def post_process(self, full_help, ctx):
                return f"[GROUP-PROCESSED]\n{full_help}"

        original_plugins = get_plugin_manager().list_plugins().copy()
        register_plugin(TestPlugin())

        try:
            @click.group(cls=PluginAwareGroup)
            def cli():
                """Test group."""
                pass

            @cli.command()
            def sub():
                """Subcommand."""
                pass

            result = runner.invoke(cli, ["--help"])
            assert "[GROUP-PROCESSED]" in result.output
        finally:
            unregister_plugin("test-marker")
            for p in original_plugins:
                register_plugin(p)


class TestWithHelpPluginsDecorator:
    """Tests for the with_help_plugins decorator."""

    def test_decorator_enables_post_processing(self, runner):
        class TestPlugin(HelpPlugin):
            name = "decorator-test"

            def post_process(self, full_help, ctx):
                return f"[DECORATED]\n{full_help}"

        original_plugins = get_plugin_manager().list_plugins().copy()
        register_plugin(TestPlugin())

        try:
            @with_help_plugins
            @click.command()
            def cli():
                """Test command."""
                pass

            result = runner.invoke(cli, ["--help"])
            assert "[DECORATED]" in result.output
        finally:
            unregister_plugin("decorator-test")
            for p in original_plugins:
                register_plugin(p)


class TestRendererIntegration:
    """Tests for renderer integration with commands."""

    def test_active_renderer_changes_output(self, runner):
        class SimpleRenderer(HelpRenderer):
            name = "simple"

            def render(self, ctx):
                return f"SIMPLE HELP FOR: {ctx.click_ctx.info_name}"

        original_renderer = get_plugin_manager().get_active_renderer()
        register_renderer(SimpleRenderer())
        set_active_renderer("simple")

        try:
            @click.command(cls=PluginAwareCommand)
            def mytool():
                """My tool."""
                pass

            result = runner.invoke(mytool, ["--help"])
            assert "SIMPLE HELP FOR: mytool" in result.output
        finally:
            set_active_renderer(None)
            get_plugin_manager().unregister_renderer("simple")


class TestHelpSection:
    """Tests for HelpSection data structure."""

    def test_help_section_creation(self):
        section = HelpSection(
            component=HelpComponent.OPTIONS,
            content="Options content",
            name="Options",
            metadata={"count": 5},
        )

        assert section.component == HelpComponent.OPTIONS
        assert section.content == "Options content"
        assert section.name == "Options"
        assert section.metadata["count"] == 5
        assert section.children == []

    def test_help_section_with_children(self):
        option1 = HelpSection(
            component=HelpComponent.OPTION_ITEM,
            content="--verbose",
            name="verbose",
        )
        option2 = HelpSection(
            component=HelpComponent.OPTION_ITEM,
            content="--quiet",
            name="quiet",
        )

        options = HelpSection(
            component=HelpComponent.OPTIONS,
            content="",
            name="Options",
            children=[option1, option2],
        )

        assert len(options.children) == 2
        assert options.children[0].name == "verbose"


class TestHelpContext:
    """Tests for HelpContext."""

    def test_help_context_creation(self, runner):
        @click.command()
        def cli():
            pass

        ctx = click.Context(cli)
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(cli, ctx, formatter)

        assert help_ctx.command is cli
        assert help_ctx.click_ctx is ctx
        assert help_ctx.formatter is formatter
        assert help_ctx.terminal_width == formatter.width
        assert help_ctx.plugin_data == {}

    def test_plugin_data_sharing(self, runner):
        @click.command()
        def cli():
            pass

        ctx = click.Context(cli)
        formatter = ctx.make_formatter()
        help_ctx = make_help_context(cli, ctx, formatter)

        # Plugins can share data through plugin_data
        help_ctx.plugin_data["shared_key"] = "shared_value"
        assert help_ctx.plugin_data["shared_key"] == "shared_value"


class TestHookSystem:
    """Tests for the hook system in HelpPluginManager."""

    def test_hooks_are_called(self, runner):
        manager = HelpPluginManager()
        hook_calls = []

        def before_hook(ctx):
            hook_calls.append("before")

        def after_hook(ctx):
            hook_calls.append("after")

        unregister_before = manager.register_hook("before_help", before_hook)
        unregister_after = manager.register_hook("after_help", after_hook)

        try:
            manager._emit_hook("before_help", None)
            manager._emit_hook("after_help", None)

            assert hook_calls == ["before", "after"]
        finally:
            unregister_before()
            unregister_after()

    def test_hook_unregister(self, runner):
        manager = HelpPluginManager()
        hook_calls = []

        def hook(ctx):
            hook_calls.append("called")

        unregister = manager.register_hook("test_event", hook)
        manager._emit_hook("test_event", None)
        assert len(hook_calls) == 1

        unregister()
        manager._emit_hook("test_event", None)
        # Should still be 1, not 2
        assert len(hook_calls) == 1


class TestGlobalPluginFunctions:
    """Tests for global plugin management functions."""

    def test_global_register_unregister(self):
        class TestPlugin(HelpPlugin):
            name = "global-test"

        original_plugins = get_plugin_manager().list_plugins().copy()

        register_plugin(TestPlugin())
        assert get_plugin_manager().get_plugin("global-test") is not None

        unregister_plugin("global-test")
        assert get_plugin_manager().get_plugin("global-test") is None

        # Restore
        for p in original_plugins:
            register_plugin(p)

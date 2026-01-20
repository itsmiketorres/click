# Help Plugin System

Click provides a powerful, extensible plugin system for customizing `--help` output. This system allows community developers to create plugins that can transform, theme, and completely reimagine help page presentation.

## Quick Start

### Using Built-in Plugins

Click includes several built-in plugins you can use immediately:

```python
import click
from click import ColorHelpPlugin, register_plugin, PluginAwareCommand

# Register the color plugin
register_plugin(ColorHelpPlugin())

@click.command(cls=PluginAwareCommand)
@click.option('--name', help='Your name')
def hello(name):
    """Say hello to someone."""
    click.echo(f'Hello, {name}!')

if __name__ == '__main__':
    hello()
```

Running `hello --help` will now display colorized help output.

### Using Alternative Renderers

Click can render help in different formats like Markdown:

```python
import click
from click import (
    MarkdownHelpRenderer,
    register_renderer,
    set_active_renderer,
    PluginAwareCommand,
)

# Register and activate Markdown renderer
register_renderer(MarkdownHelpRenderer())
set_active_renderer("markdown")

@click.command(cls=PluginAwareCommand)
@click.option('--name', help='Your name')
def hello(name):
    """Say hello to someone."""
    click.echo(f'Hello, {name}!')
```

## Creating Custom Plugins

### Basic Plugin

Create a plugin by subclassing `HelpPlugin`:

```python
from click import HelpPlugin, register_plugin

class EmojiHeadingsPlugin(HelpPlugin):
    name = "emoji-headings"
    priority = 100  # Higher runs later

    def process_heading(self, heading, ctx):
        icons = {
            "Options": "⚙️",
            "Commands": "📁",
            "Arguments": "📥",
        }
        icon = icons.get(heading, "📌")
        return f"{icon} {heading}"

# Register globally
register_plugin(EmojiHeadingsPlugin())
```

### Available Processing Hooks

Plugins can override these methods to customize different parts of help:

| Method | Description |
|--------|-------------|
| `process_usage(usage, ctx)` | Modify the usage line |
| `process_description(desc, ctx)` | Modify command description |
| `process_heading(heading, ctx)` | Modify section headings |
| `process_option(name, help, ctx)` | Modify option entries |
| `process_command(name, help, ctx)` | Modify command entries |
| `process_argument(name, help, ctx)` | Modify argument entries |
| `process_epilog(epilog, ctx)` | Modify epilog text |
| `post_process(full_help, ctx)` | Final processing of complete output |

### Plugin Lifecycle

Plugins can implement lifecycle methods:

```python
class StatefulPlugin(HelpPlugin):
    name = "stateful"

    def activate(self, ctx):
        """Called when help generation begins."""
        self.start_time = time.time()

    def deactivate(self, ctx):
        """Called when help generation ends."""
        duration = time.time() - self.start_time
        print(f"Help generated in {duration:.3f}s")
```

### Plugin Priority

Plugins run in priority order (lower numbers first):

```python
class EarlyPlugin(HelpPlugin):
    name = "early"
    priority = 10  # Runs first

class LatePlugin(HelpPlugin):
    name = "late"
    priority = 100  # Runs last
```

Default priorities:
- 0-10: Internal/core processing
- 50: Default for custom plugins
- 100+: Post-processing and final transformations

## Creating Custom Renderers

For complete control over help output format, create a renderer:

```python
from click import HelpRenderer, register_renderer

class JsonHelpRenderer(HelpRenderer):
    name = "json"

    def render(self, ctx):
        import json
        from click import Group

        cmd = ctx.command
        data = {
            "name": ctx.click_ctx.info_name,
            "description": cmd.help,
            "options": [],
            "commands": [],
        }

        # Add options
        for param in cmd.get_params(ctx.click_ctx):
            if hasattr(param, "opts"):
                record = param.get_help_record(ctx.click_ctx)
                if record:
                    data["options"].append({
                        "flags": record[0],
                        "help": record[1],
                    })

        # Add commands for groups
        if isinstance(cmd, Group):
            for name in cmd.list_commands(ctx.click_ctx):
                subcmd = cmd.get_command(ctx.click_ctx, name)
                if subcmd and not subcmd.hidden:
                    data["commands"].append({
                        "name": name,
                        "help": subcmd.get_short_help_str(),
                    })

        return json.dumps(data, indent=2)

register_renderer(JsonHelpRenderer())
```

### Conditional Rendering

Renderers can be selective about which commands they support:

```python
class GroupOnlyRenderer(HelpRenderer):
    name = "group-only"

    def supports_command(self, command):
        from click import Group
        return isinstance(command, Group)

    def render(self, ctx):
        # Only called for Group commands
        ...
```

## Enabling Plugins for Commands

### Option 1: Plugin-Aware Command Classes

The cleanest approach is to use `PluginAwareCommand` or `PluginAwareGroup`:

```python
@click.command(cls=PluginAwareCommand)
def cli():
    """My command."""
    pass

@click.group(cls=PluginAwareGroup)
def app():
    """My application."""
    pass
```

### Option 2: Decorator

For existing code, use the `@with_help_plugins` decorator:

```python
@with_help_plugins
@click.command()
def cli():
    """My command."""
    pass
```

### Option 3: Custom Class with Mixin

Create custom command classes with the mixin:

```python
from click import PluginAwareCommandMixin, Command

class MyCommand(PluginAwareCommandMixin, Command):
    # Additional customizations
    pass
```

## Advanced Features

### Sharing Data Between Plugins

Plugins can communicate through `HelpContext.plugin_data`:

```python
class DataProducerPlugin(HelpPlugin):
    name = "producer"
    priority = 10

    def activate(self, ctx):
        ctx.plugin_data["theme"] = "dark"

class DataConsumerPlugin(HelpPlugin):
    name = "consumer"
    priority = 50

    def process_heading(self, heading, ctx):
        theme = ctx.plugin_data.get("theme", "light")
        if theme == "dark":
            return f"\033[1;37m{heading}\033[0m"
        return heading
```

### Hook System

Register callbacks for help generation events:

```python
from click import get_plugin_manager

manager = get_plugin_manager()

def log_help_request(ctx):
    print(f"Help requested for: {ctx.click_ctx.info_name}")

unregister = manager.register_hook("before_help", log_help_request)

# Later, to remove:
unregister()
```

Available hooks:
- `before_help`: Called before help generation
- `after_help`: Called after help generation
- `before_section`: Called before each section
- `after_section`: Called after each section

### Entry Points Integration

Plugins can be auto-discovered from installed packages:

```python
from click import load_plugins_from_entry_points, load_renderers_from_entry_points

# Load all plugins from installed packages
loaded = load_plugins_from_entry_points()
print(f"Loaded plugins: {loaded}")

# Load all renderers
renderers = load_renderers_from_entry_points()
```

To make your plugin package discoverable, add to `pyproject.toml`:

```toml
[project.entry-points."click.help_plugins"]
my-plugin = "my_package:MyPlugin"

[project.entry-points."click.help_renderers"]
my-renderer = "my_package:MyRenderer"
```

## Built-in Plugins Reference

### ColorHelpPlugin

Adds ANSI color codes to help output:

```python
from click import ColorHelpPlugin, register_plugin

plugin = ColorHelpPlugin(
    usage_color="\033[36m",     # Cyan
    heading_color="\033[33m",   # Yellow
    option_color="\033[32m",    # Green
    command_color="\033[34m",   # Blue
)
register_plugin(plugin)
```

### CompactHelpPlugin

Reduces vertical whitespace:

```python
from click import CompactHelpPlugin, register_plugin

register_plugin(CompactHelpPlugin())
```

## Built-in Renderers Reference

### MarkdownHelpRenderer

Outputs help in Markdown format:

```python
from click import MarkdownHelpRenderer, register_renderer, set_active_renderer

register_renderer(MarkdownHelpRenderer())
set_active_renderer("markdown")
```

### ManPageRenderer

Outputs help in man page (groff) format:

```python
from click import ManPageRenderer, register_renderer, set_active_renderer

register_renderer(ManPageRenderer())
set_active_renderer("man")
```

## Example: Complete Theme Plugin

Here's a complete example of a sophisticated theme plugin:

```python
import click
from click import (
    HelpPlugin,
    HelpContext,
    register_plugin,
    PluginAwareCommand,
)

class BoxedHelpPlugin(HelpPlugin):
    """Wrap help output in a decorative box."""

    name = "boxed-help"
    priority = 150  # Run after all other processing

    def __init__(self, width=60, char="═"):
        self.width = width
        self.char = char

    def post_process(self, full_help, ctx):
        lines = full_help.split("\n")
        max_len = min(self.width, max(len(line) for line in lines))

        top = f"╔{self.char * max_len}╗"
        bottom = f"╚{self.char * max_len}╝"

        boxed_lines = [top]
        for line in lines:
            padded = line.ljust(max_len)
            boxed_lines.append(f"║{padded}║")
        boxed_lines.append(bottom)

        return "\n".join(boxed_lines)


# Usage
register_plugin(BoxedHelpPlugin(width=70))

@click.command(cls=PluginAwareCommand)
@click.option("--name", default="World", help="Name to greet")
def hello(name):
    """A friendly greeting command."""
    click.echo(f"Hello, {name}!")

if __name__ == "__main__":
    hello()
```

## Migration Guide

### From Custom HelpFormatter

If you've been using a custom `HelpFormatter`, migrate to plugins:

**Before:**
```python
class MyFormatter(click.HelpFormatter):
    def write_heading(self, heading):
        self.write(f"=== {heading} ===\n")

@click.command()
@click.pass_context
def cli(ctx):
    ctx.formatter_class = MyFormatter
```

**After:**
```python
class HeadingPlugin(HelpPlugin):
    name = "custom-headings"

    def process_heading(self, heading, ctx):
        return f"=== {heading} ==="

register_plugin(HeadingPlugin())

@click.command(cls=PluginAwareCommand)
def cli():
    pass
```

### From Overridden format_* Methods

**Before:**
```python
class MyCommand(click.Command):
    def format_help(self, ctx, formatter):
        formatter.write("CUSTOM HEADER\n\n")
        super().format_help(ctx, formatter)
```

**After:**
```python
class HeaderPlugin(HelpPlugin):
    name = "header"
    priority = 1  # Run early

    def post_process(self, full_help, ctx):
        return f"CUSTOM HEADER\n\n{full_help}"
```

## Best Practices

1. **Choose meaningful priorities**: Use 0-10 for essential processing, 50 for standard plugins, 100+ for cosmetic changes.

2. **Be a good citizen**: Don't break other plugins. Process input and return valid output.

3. **Handle color correctly**: Check `ctx.color` before adding ANSI codes.

4. **Use entry points for distribution**: Makes your plugin automatically available when installed.

5. **Document your plugin**: Include examples and configuration options.

6. **Test with different commands**: Ensure your plugin works with commands, groups, and various option types.

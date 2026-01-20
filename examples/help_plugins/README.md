# Custom Help Plugin Demo

This example demonstrates Click's help plugin system, which allows you to
create infinitely customizable `--help` pages.

## Running the Demo

```bash
# View default help
python custom_help.py --help

# Try different help formats with the 'demo' command
python custom_help.py demo default
python custom_help.py demo emoji
python custom_help.py demo boxed
python custom_help.py demo fancy
python custom_help.py demo markdown

# View subcommand help
python custom_help.py greet --help
python custom_help.py calc --help

# See registered plugins
python custom_help.py info -v
```

## What's Demonstrated

### Custom Plugins

1. **EmojiHelpPlugin** - Adds emoji icons to section headings
2. **BoxedHelpPlugin** - Wraps help output in a decorative Unicode box
3. **FooterPlugin** - Adds a footer message to help output
4. **UppercaseHeadingsPlugin** - Converts headings to uppercase
5. **OptionHighlightPlugin** - Marks required options with `*`

### Custom Renderer

- **SimpleMarkdownRenderer** - Outputs help in Markdown format

### Integration Patterns

- Using `PluginAwareGroup` for plugin support
- Dynamically enabling/disabling plugins at runtime
- Switching between text plugins and full renderers
- Custom `--help-format` option to select styles

## Creating Your Own Plugins

```python
from click import HelpPlugin, HelpContext, register_plugin

class MyPlugin(HelpPlugin):
    name = "my-plugin"
    priority = 100  # Higher = runs later

    def process_heading(self, heading: str, ctx: HelpContext) -> str:
        return f">> {heading} <<"

    def post_process(self, full_help: str, ctx: HelpContext) -> str:
        return f"HEADER\n\n{full_help}\n\nFOOTER"

register_plugin(MyPlugin())
```

## Plugin Hook Methods

| Method | Description |
|--------|-------------|
| `process_usage()` | Modify the usage line |
| `process_description()` | Modify command description |
| `process_heading()` | Modify section headings |
| `process_option()` | Modify individual options |
| `process_command()` | Modify command entries |
| `process_epilog()` | Modify epilog text |
| `post_process()` | Final transformation of complete output |

## See Also

- [Help Plugins Documentation](../../docs/help-plugins.md)
- [Help System Internals](../../docs/help-system-internals.md)

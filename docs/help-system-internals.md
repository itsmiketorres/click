# Click Help System Internals

This document explains how Click's `--help` pages are generated internally. Understanding this architecture is essential for developers who want to customize or extend the help system.

## Overview

Click's help system is built on a layered architecture:

1. **Commands** (`Command`, `Group`) - Define the structure and content to display
2. **HelpFormatter** - Handles text formatting, indentation, and layout
3. **Context** - Provides configuration and creates the formatter

## The Help Generation Flow

When a user invokes `--help`, the following sequence occurs:

```
User invokes --help
       │
       ▼
help_option callback (decorators.py:536-540)
       │
       ▼
ctx.get_help() (core.py:746-750)
       │
       ▼
command.get_help(ctx) (core.py:1088-1095)
       │
       ▼
command.format_help(ctx, formatter) (core.py:1120-1135)
       │
       ├─► format_usage()
       ├─► format_help_text()
       ├─► format_options()
       └─► format_epilog()
       │
       ▼
formatter.getvalue() → Help text string
```

## Key Components

### 1. The Help Option (`decorators.py:527-551`)

The `--help` option is added to commands via the `help_option` decorator:

```python
def help_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]:
    def show_help(ctx: Context, param: Parameter, value: bool) -> None:
        if value and not ctx.resilient_parsing:
            echo(ctx.get_help(), color=ctx.color)
            ctx.exit()

    # ... configuration ...
    kwargs.setdefault("callback", show_help)
    return option(*param_decls, **kwargs)
```

By default, commands automatically add a help option via `add_help_option=True`.

### 2. Context (`core.py:169-871`)

The `Context` class is responsible for:

- **Creating the formatter** via `make_formatter()` (line 561-573)
- **Storing configuration** like `terminal_width`, `max_content_width`, and `color`
- **Providing `formatter_class`** attribute (line 271) for customization

Key customization point:
```python
class Context:
    # The formatter class to create with make_formatter()
    formatter_class: type[HelpFormatter] = HelpFormatter

    def make_formatter(self) -> HelpFormatter:
        return self.formatter_class(
            width=self.terminal_width,
            max_width=self.max_content_width
        )
```

### 3. Command (`core.py:873-1486`)

The `Command` class orchestrates help generation through these methods:

#### `get_help(ctx)` (line 1088-1095)
Entry point that creates formatter and returns final help string:
```python
def get_help(self, ctx: Context) -> str:
    formatter = ctx.make_formatter()
    self.format_help(ctx, formatter)
    return formatter.getvalue().rstrip("\n")
```

#### `format_help(ctx, formatter)` (line 1120-1135)
Orchestrates the help page sections:
```python
def format_help(self, ctx: Context, formatter: HelpFormatter) -> None:
    self.format_usage(ctx, formatter)
    self.format_help_text(ctx, formatter)
    self.format_options(ctx, formatter)
    self.format_epilog(ctx, formatter)
```

#### `format_usage(ctx, formatter)` (line 1027-1033)
Generates the "Usage: ..." line:
```python
def format_usage(self, ctx: Context, formatter: HelpFormatter) -> None:
    pieces = self.collect_usage_pieces(ctx)
    formatter.write_usage(ctx.command_path, " ".join(pieces))
```

#### `format_help_text(ctx, formatter)` (line 1137-1159)
Writes the command's docstring/help text with deprecation notices.

#### `format_options(ctx, formatter)` (line 1161-1171)
Writes all options in a definition list format:
```python
def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
    opts = []
    for param in self.get_params(ctx):
        rv = param.get_help_record(ctx)
        if rv is not None:
            opts.append(rv)

    if opts:
        with formatter.section(_("Options")):
            formatter.write_dl(opts)
```

#### `format_epilog(ctx, formatter)` (line 1173-1180)
Writes the epilog text at the end of the help page.

### 4. Group (`core.py:1503-1951`)

Groups extend commands with an additional method:

#### `format_commands(ctx, formatter)` (line 1797-1823)
Lists all subcommands:
```python
def format_commands(self, ctx: Context, formatter: HelpFormatter) -> None:
    commands = []
    for subcommand in self.list_commands(ctx):
        cmd = self.get_command(ctx, subcommand)
        if cmd is None or cmd.hidden:
            continue
        commands.append((subcommand, cmd))

    if commands:
        with formatter.section(_("Commands")):
            rows = [(name, cmd.get_short_help_str(limit))
                    for name, cmd in commands]
            formatter.write_dl(rows)
```

### 5. HelpFormatter (`formatting.py:104-280`)

The formatter handles all text layout and formatting:

#### Core Properties
- `indent_increment` - Spaces added per indentation level (default: 2)
- `width` - Terminal width (auto-detected, clamped to max 80)
- `current_indent` - Current indentation level
- `buffer` - Accumulated output strings

#### Writing Methods

| Method | Purpose |
|--------|---------|
| `write(string)` | Write raw string to buffer |
| `write_usage(prog, args, prefix)` | Write "Usage: prog args" line |
| `write_heading(heading)` | Write section heading with colon |
| `write_paragraph()` | Write blank line separator |
| `write_text(text)` | Write wrapped, indented text |
| `write_dl(rows)` | Write definition list (options, commands) |

#### Context Managers

```python
with formatter.section("Options"):
    # Writes heading, indents content
    formatter.write_dl(options)

with formatter.indentation():
    # Increases indent for nested content
    formatter.write_text("Indented text")
```

#### Text Wrapping (`formatting.py:31-101`)

The `wrap_text()` function provides intelligent text wrapping:
- Preserves paragraphs (separated by blank lines)
- Supports `\b` marker to prevent rewrapping of specific paragraphs
- Handles initial and subsequent indentation

### 6. Parameter Help Records

Each parameter type provides its own help formatting:

#### Option.get_help_record(ctx) (`core.py:2988-3031`)
Returns `(option_string, help_text)` tuple:
```python
def get_help_record(self, ctx: Context) -> tuple[str, str] | None:
    if self.hidden:
        return None

    # Build option string: "-f, --file FILE"
    rv = [_write_opts(self.opts)]
    if self.secondary_opts:
        rv.append(_write_opts(self.secondary_opts))

    # Build help text with extras: "[default: x; required]"
    help = self.help or ""
    extra = self.get_help_extra(ctx)
    # ... format extras ...

    return " / ".join(rv), help
```

#### Option.get_help_extra(ctx) (`core.py:3033-3115`)
Gathers extra information to display:
- Environment variable names
- Default values
- Range constraints
- Required status

## Current Customization Points

### 1. Custom Formatter Class

```python
class MyFormatter(click.HelpFormatter):
    def write_heading(self, heading: str) -> None:
        self.write(f"\n=== {heading} ===\n")

@click.command()
@click.pass_context
def cli(ctx):
    ctx.formatter_class = MyFormatter
```

### 2. Override format_* Methods

```python
class MyCommand(click.Command):
    def format_help(self, ctx, formatter):
        formatter.write("Custom header\n\n")
        super().format_help(ctx, formatter)
        formatter.write("\nCustom footer\n")
```

### 3. Custom Context Class

```python
class MyContext(click.Context):
    formatter_class = MyFormatter

@click.command(context_settings={"_context_class": MyContext})
def cli():
    pass
```

## Limitations of Current System

1. **Tight Coupling**: Format methods are bound to Command/Group classes
2. **Limited Extensibility**: No plugin discovery mechanism
3. **Monolithic Formatters**: One formatter does all formatting
4. **No Theming**: Colors and styles require custom formatters
5. **Hard-coded Structure**: Section order is fixed in `format_help()`

## Related Files

| File | Purpose |
|------|---------|
| `src/click/formatting.py` | HelpFormatter and text wrapping |
| `src/click/core.py` | Command, Group, Context, Parameter classes |
| `src/click/decorators.py` | help_option decorator |
| `src/click/utils.py` | make_default_short_help() |
| `tests/test_formatting.py` | Formatting tests |

# Utilities

```{currentmodule} click
```

Besides the functionality that Click provides to interface with argument parsing and handling, it also provides a bunch
of addon functionality that is useful for writing command line utilities.

## Printing to Stdout

The most obvious helper is the {func}`echo` function, which in many ways works like the Python `print` statement or
function. The main difference is that it works the same in many different terminal environments.

Example:

```python
import click

click.echo('Hello World!')
```

It can output both text and binary data. It will emit a trailing newline by default, which needs to be suppressed by
passing `nl=False`:

```python
click.echo(b'\xe2\x98\x83', nl=False)
```

Last but not least {func}`echo` uses click's intelligent internal output streams to stdout and stderr which support
unicode output on the Windows console. This means for as long as you are using `click.echo` you can output unicode
characters (there are some limitations on the default font with regards to which characters can be displayed).

```{versionadded} 6.0
```

Click emulates output streams on Windows to support unicode to the Windows console through separate APIs. For more
information see {doc}`wincmd`.

```{versionadded} 3.0
```

You can also easily print to standard error by passing `err=True`:

```python
click.echo('Hello World!', err=True)
```

(ansi-colors)=

## ANSI Colors

```{versionadded} 2.0
```

The {func}`echo` function supports ANSI colors and styles. On Windows this uses [colorama](https://pypi.org/project/colorama/).

Primarily this means that:

- Click's {func}`echo` function will automatically strip ANSI color codes if the stream is not connected to a terminal.
- the {func}`echo` function will transparently connect to the terminal on Windows and translate ANSI codes to terminal
  API calls. This means that colors will work on Windows the same way they do on other operating systems.

On Windows, Click uses colorama without calling `colorama.init()`. You can still call that in your code, but it's not
required for Click.

For styling a string, the {func}`style` function can be used:

```python
import click

click.echo(click.style('Hello World!', fg='green'))
click.echo(click.style('Some more text', bg='blue', fg='white'))
click.echo(click.style('ATTENTION', blink=True, bold=True))
```

The combination of {func}`echo` and {func}`style` is also available in a single function called {func}`secho`:

```python
click.secho('Hello World!', fg='green')
click.secho('Some more text', bg='blue', fg='white')
click.secho('ATTENTION', blink=True, bold=True)
```

## Pager Support

In some situations, you might want to show long texts on the terminal and let a user scroll through it. This can be
achieved by using the {func}`echo_via_pager` function which works similarly to the {func}`echo` function, but always
writes to stdout and, if possible, through a pager.

Example:

```{eval-rst}
.. click:example::
    @click.command()
    def less():
        click.echo_via_pager("\n".join(f"Line {idx}" for idx in range(200)))
```

If you want to use the pager for a lot of text, especially if generating everything in advance would take a lot of time,
you can pass a generator (or generator function) instead of a string:

```{eval-rst}
.. click:example::
    def _generate_output():
        for idx in range(50000):
            yield f"Line {idx}\n"

    @click.command()
    def less():
        click.echo_via_pager(_generate_output())
```

## Screen Clearing

```{versionadded} 2.0
```

To clear the terminal screen, you can use the {func}`clear` function that is provided starting with Click 2.0. It does
what the name suggests: it clears the entire visible screen in a platform-agnostic way:

```python
import click
click.clear()
```

## Getting Characters from Terminal

```{versionadded} 2.0
```

Normally, when reading input from the terminal, you would read from standard input. However, this is buffered input and
will not show up until the line has been terminated. In certain circumstances, you might not want to do that and instead
read individual characters as they are being written.

For this, Click provides the {func}`getchar` function which reads a single character from the terminal buffer and
returns it as a Unicode character.

Note that this function will always read from the terminal, even if stdin is instead a pipe.

Example:

```python
import click

click.echo('Continue? [yn] ', nl=False)
c = click.getchar()
click.echo()
if c == 'y':
    click.echo('We will go on')
elif c == 'n':
    click.echo('Abort!')
else:
    click.echo('Invalid input :(')
```

Note that this reads raw input, which means that things like arrow keys will show up in the platform's native escape
format. The only characters translated are `^C` and `^D` which are converted into keyboard interrupts and end of file
exceptions respectively. This is done because otherwise, it's too easy to forget about that and to create scripts that
cannot be properly exited.

## Waiting for Key Press

```{versionadded} 2.0
```

Sometimes, it's useful to pause until the user presses any key on the keyboard. This is especially useful on Windows
where `cmd.exe` will close the window at the end of the command execution by default, instead of waiting.

In click, this can be accomplished with the {func}`pause` function. This function will print a quick message to the
terminal (which can be customized) and wait for the user to press a key. In addition to that, it will also become a NOP
(no operation instruction) if the script is not run interactively.

Example:

```python
import click
click.pause()
```

## Launching Editors

```{versionadded} 2.0
```

Click supports launching editors automatically through {func}`edit`. This is very useful for asking users for multi-line
input. It will automatically open the user's defined editor or fall back to a sensible default. If the user closes the
editor without saving, the return value will be `None`, otherwise the entered text.

Example usage:

```python
import click

def get_commit_message():
    MARKER = '# Everything below is ignored\n'
    message = click.edit('\n\n' + MARKER)
    if message is not None:
        return message.split(MARKER, 1)[0].rstrip('\n')
```

Alternatively, the function can also be used to launch editors for files by a specific filename. In this case, the
return value is always `None`.

Example usage:

```python
import click
click.edit(filename='/etc/passwd')
```

## Launching Applications

```{versionadded} 2.0
```

Click supports launching applications through {func}`launch`. This can be used to open the default application
associated with a URL or filetype. This can be used to launch web browsers or picture viewers, for instance. In addition
to this, it can also launch the file manager and automatically select the provided file.

Example usage:

```python
click.launch("https://click.palletsprojects.com/")
click.launch("/my/downloaded/file.txt", locate=True)
```

## Printing Filenames

Because filenames might not be Unicode, formatting them can be a bit tricky.

The way this works with click is through the {func}`format_filename` function. It does a best-effort conversion of the
filename to Unicode and will never fail. This makes it possible to use these filenames in the context of a full Unicode
string.

Example:

```python
click.echo(f"Path: {click.format_filename(b'foo.txt')}")
```

## Standard Streams

For command line utilities, it's very important to get access to input and output streams reliably. Python generally
provides access to these streams through `sys.stdout` and friends, but unfortunately, there are API differences between
2.x and 3.x, especially with regards to how these streams respond to Unicode and binary data.

Because of this, click provides the {func}`get_binary_stream` and {func}`get_text_stream` functions, which produce
consistent results with different Python versions and for a wide variety of terminal configurations.

The end result is that these functions will always return a functional stream object (except in very odd cases; see
{doc}`/unicode-support`).

Example:

```python
import click

stdin_text = click.get_text_stream('stdin')
stdout_binary = click.get_binary_stream('stdout')
```

```{versionadded} 6.0
```

Click now emulates output streams on Windows to support unicode to the Windows console through separate APIs. For more
information see {doc}`wincmd`.

## Intelligent File Opening

```{versionadded} 3.0
```

Starting with Click 3.0 the logic for opening files from the {func}`File` type is exposed through the {func}`open_file`
function. It can intelligently open stdin/stdout as well as any other file.

Example:

```python
import click

stdout = click.open_file('-', 'w')
test_file = click.open_file('test.txt', 'w')
```

If stdin or stdout are returned, the return value is wrapped in a special file where the context manager will prevent
the closing of the file. This makes the handling of standard streams transparent and you can always use it like this:

```python
with click.open_file(filename, 'w') as f:
    f.write('Hello World!\n')
```

## Finding Application Folders

```{versionadded} 2.0
```

Very often, you want to open a configuration file that belongs to your application. However, different operating systems
store these configuration files in different locations depending on their standards. Click provides a
{func}`get_app_dir` function which returns the most appropriate location for per-user config files for your application
depending on the OS.

Example usage:

```python
import os
import click
import ConfigParser

APP_NAME = 'My Application'
def read_config():
cfg = os.path.join(click.get_app_dir(APP_NAME), 'config.ini')
parser = ConfigParser.RawConfigParser()
parser.read([cfg])
rv = {}
for section in parser.sections():
    for key, value in parser.items(section):
        rv[f"{section}.{key}"] = value
return rv
```

## Loading Spinners

```{versionadded} 8.3
```

When your CLI application is doing background work where the total amount of work is unknown (such as API calls,
file operations, or network requests), you can display a loading spinner to indicate activity. Click provides the
{func}`spinner` function for this purpose.

Basic usage:

```python
import click

with click.spinner("Fetching data"):
    fetch_data_from_api()
```

The spinner animates in the terminal while the work is being done, and shows a checkmark (✓) when completed
successfully, or an X (✗) if an exception occurred.

### Spinner Styles

Click includes many built-in spinner styles. You can see all available styles with {func}`spinner_styles`:

```python
import click

# List all available styles
print(click.spinner_styles())
```

Use the `style` parameter to choose a different animation:

```python
with click.spinner("Loading", style="line"):
    do_work()

with click.spinner("Processing", style="arc"):
    process_data()
```

### Available Animations

Below are all built-in spinner styles. The `|` characters mark the start and end of each animation cycle:

| Style | Animation Frames |
|-------|------------------|
| `arc` | \| ◜ ◠ ◝ ◞ ◡ ◟ \| |
| `arrow` | \| ← ↖ ↑ ↗ → ↘ ↓ ↙ \| |
| `balloon` | \| . o O @ * \| |
| `bar` | \| ▁ ▂ ▃ ▄ ▅ ▆ ▇ █ ▇ ▆ ▅ ▄ ▃ ▂ \| |
| `bounce` | \| ⠁ ⠂ ⠄ ⠂ \| |
| `box_bounce` | \| ▖ ▘ ▝ ▗ \| |
| `circle` | \| ◐ ◓ ◑ ◒ \| |
| `clock` | \| 🕐 🕑 🕒 🕓 🕔 🕕 🕖 🕗 🕘 🕙 🕚 🕛 \| |
| `dots` | \| ⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏ \| |
| `dots2` | \| ⣾ ⣽ ⣻ ⢿ ⡿ ⣟ ⣯ ⣷ \| |
| `earth` | \| 🌍 🌎 🌏 \| |
| `flip` | \| _ _ _ - \` \` ' ´ - _ _ _ \| |
| `grow_horizontal` | \| ▏ ▎ ▍ ▌ ▋ ▊ ▉ ▊ ▋ ▌ ▍ ▎ \| |
| `grow_vertical` | \| ▁ ▃ ▄ ▅ ▆ ▇ ▆ ▅ ▄ ▃ \| |
| `hamburger` | \| ☱ ☲ ☴ \| |
| `line` | \| - \\ \| / \| |
| `moon` | \| 🌑 🌒 🌓 🌔 🌕 🌖 🌗 🌘 \| |
| `pipe` | \| ┤ ┘ ┴ └ ├ ┌ ┬ ┐ \| |
| `pulse` | \| █ ▓ ▒ ░ ▒ ▓ \| |
| `simple_dots` | \| . .. ... (empty) \| |
| `simple_dots_scrolling` | \| .˽˽ ..˽ ... ˽.. ˽˽. ˽˽˽ \| |
| `square` | \| ◰ ◳ ◲ ◱ \| |
| `star` | \| ✶ ✸ ✹ ✺ ✹ ✷ \| |
| `toggle` | \| ⊶ ⊷ \| |

Note: In `simple_dots_scrolling`, `˽` represents a space character.

### Custom Animation Frames

You can provide your own animation frames:

```python
with click.spinner("Loading", frames=["○", "◔", "◑", "◕", "●"]):
    do_work()
```

### Updating the Label

You can update the spinner's label during execution to show progress:

```python
with click.spinner("Starting") as sp:
    step_one()
    sp.update("Processing step 2...")
    step_two()
    sp.update("Finalizing...")
    finalize()
```

### Colored Spinners

There are two ways to add color to spinners:

**Simple coloring** using `spinner_color`:

```python
with click.spinner("Loading", spinner_color="cyan"):
    do_work()

with click.spinner("Saving", style="dots", spinner_color="green"):
    save_data()
```

**Advanced coloring** using {func}`colorize_frames` for full control over styles:

```python
from click._spinner import SPINNER_STYLES

# Create cyan bold dots
cyan_dots = click.colorize_frames(SPINNER_STYLES["dots"], fg="cyan", bold=True)
with click.spinner("Loading", frames=cyan_dots):
    do_work()

# Create magenta italic arrows
fancy_arrows = click.colorize_frames(
    SPINNER_STYLES["arrow"],
    fg="magenta",
    italic=True
)
with click.spinner("Processing", frames=fancy_arrows):
    process_data()

# Use RGB colors (24-bit true color)
rgb_spinner = click.colorize_frames(
    SPINNER_STYLES["circle"],
    fg=(255, 128, 0)  # Orange
)
with click.spinner("Compiling", frames=rgb_spinner):
    compile_code()
```

### Multi-Color and Rainbow Effects

The {func}`colorize_frames` function can apply different colors to each frame by passing a list
of colors. The colors cycle through the frames, creating rainbow or gradient effects:

```python
from click._spinner import SPINNER_STYLES

# Rainbow spinner - each frame gets a different color
rainbow = click.colorize_frames(
    SPINNER_STYLES["dots"],
    fg=["red", "yellow", "green", "cyan", "blue", "magenta"]
)
with click.spinner("Rainbow loading", frames=rainbow):
    do_work()

# RGB gradient from red to green
gradient_colors = [
    (255, 0, 0),      # Red
    (255, 128, 0),    # Orange
    (255, 255, 0),    # Yellow
    (128, 255, 0),    # Yellow-green
    (0, 255, 0),      # Green
]
gradient = click.colorize_frames(SPINNER_STYLES["bar"], fg=gradient_colors)
with click.spinner("Progress", frames=gradient):
    do_work()

# Alternating colors
alternating = click.colorize_frames(
    SPINNER_STYLES["toggle"],
    fg=["bright_white", "bright_cyan"]
)
with click.spinner("Syncing", frames=alternating):
    sync_data()

# Color cycle with fewer colors than frames (colors repeat)
ocean = click.colorize_frames(
    SPINNER_STYLES["dots"],  # 10 frames
    fg=["blue", "cyan"]      # 2 colors cycle: blue, cyan, blue, cyan...
)
with click.spinner("Downloading", frames=ocean):
    download_file()
```

You can also apply multi-color backgrounds:

```python
# Multi-color background
fancy = click.colorize_frames(
    SPINNER_STYLES["square"],
    fg="white",
    bg=["red", "green", "blue", "yellow"]
)
with click.spinner("Processing", frames=fancy):
    do_work()
```

The {func}`colorize_frames` function accepts all the same styling options as {func}`style`:
`fg`, `bg`, `bold`, `dim`, `underline`, `overline`, `italic`, `blink`, `reverse`, and `strikethrough`.

### Customizing Completion Text

You can customize the text shown when the spinner completes:

```python
with click.spinner(
    "Deploying",
    finished_text="deployed successfully",
    failed_text="deployment failed"
):
    deploy_application()
```

### Animation Speed

Control the animation speed with the `interval` parameter (in seconds):

```python
# Faster animation
with click.spinner("Loading", interval=0.05):
    do_work()

# Slower animation
with click.spinner("Loading", interval=0.2):
    do_work()
```

### Non-TTY Behavior

When output is not a terminal (e.g., when redirected to a file or in a CI environment), the spinner will simply print
the label once without animation. This ensures your output remains useful in all environments.

## Showing Progress Bars

Sometimes, you have command line scripts that need to process a lot of data, but you want to quickly show the user some
progress about how long that will take. Click supports simple progress bar rendering for that through the
{func}`progressbar` function.

```{note} If you find that you have requirements beyond what Click's progress bar supports, try using [tqdm](https://tqdm.github.io/).
```

The basic usage is very simple: the idea is that you have an iterable that you want to operate on. For each item in the
iterable it might take some time to do processing. So say you have a loop like this:

```python
for user in all_the_users_to_process:
    modify_the_user(user)
```

To hook this up with an automatically updating progress bar, all you need to do is to change the code to this:

```python
import click

with click.progressbar(all_the_users_to_process) as bar:
    for user in bar:
        modify_the_user(user)
```

Click will then automatically print a progress bar to the terminal and calculate the remaining time for you. The
calculation of remaining time requires that the iterable has a length. If it does not have a length but you know the
length, you can explicitly provide it:

```python
with click.progressbar(all_the_users_to_process,
                       length=number_of_users) as bar:
    for user in bar:
        modify_the_user(user)
```

Note that {func}`progressbar` updates the bar *after* each iteration of the loop. So code like this will render
correctly:

```python
import time

with click.progressbar([1, 2, 3]) as bar:
    for x in bar:
        print(f"sleep({x})...")
        time.sleep(x)
```

Another useful feature is to associate a label with the progress bar which will be shown preceding the progress bar:

```python
with click.progressbar(all_the_users_to_process,
                       label='Modifying user accounts',
                       length=number_of_users) as bar:
    for user in bar:
        modify_the_user(user)
```

Sometimes, one may need to iterate over an external iterator, and advance the progress bar irregularly. To do so, you
need to specify the length (and no iterable), and use the update method on the context return value instead of iterating
directly over it:

```python
with click.progressbar(length=total_size,
                       label='Unzipping archive') as bar:
    for archive in zip_file:
        archive.extract()
        bar.update(archive.size)
```

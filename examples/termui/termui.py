import math
import random
import time

import click


@click.group()
def cli():
    """This script showcases different terminal UI helpers in Click."""
    pass


@cli.command()
def colordemo():
    """Demonstrates ANSI color support."""
    for color in "red", "green", "blue":
        click.echo(click.style(f"I am colored {color}", fg=color))
        click.echo(click.style(f"I am background colored {color}", bg=color))


@cli.command()
def pager():
    """Demonstrates using the pager."""
    lines = []
    for x in range(200):
        lines.append(f"{click.style(str(x), fg='green')}. Hello World!")
    click.echo_via_pager("\n".join(lines))


@cli.command()
@click.option(
    "--count",
    default=8000,
    type=click.IntRange(1, 100000),
    help="The number of items to process.",
)
def progress(count):
    """Demonstrates the progress bar."""
    items = range(count)

    def process_slowly(item):
        time.sleep(0.002 * random.random())

    def filter(items):
        for item in items:
            if random.random() > 0.3:
                yield item

    with click.progressbar(
        items, label="Processing accounts", fill_char=click.style("#", fg="green")
    ) as bar:
        for item in bar:
            process_slowly(item)

    def show_item(item):
        if item is not None:
            return f"Item #{item}"

    with click.progressbar(
        filter(items),
        label="Committing transaction",
        fill_char=click.style("#", fg="yellow"),
        item_show_func=show_item,
    ) as bar:
        for item in bar:
            process_slowly(item)

    with click.progressbar(
        length=count,
        label="Counting",
        bar_template="%(label)s  %(bar)s | %(info)s",
        fill_char=click.style("█", fg="cyan"),
        empty_char=" ",
    ) as bar:
        for item in bar:
            process_slowly(item)

    with click.progressbar(
        length=count,
        width=0,
        show_percent=False,
        show_eta=False,
        fill_char=click.style("#", fg="magenta"),
    ) as bar:
        for item in bar:
            process_slowly(item)

    # 'Non-linear progress bar'
    steps = [math.exp(x * 1.0 / 20) - 1 for x in range(20)]
    count = int(sum(steps))
    with click.progressbar(
        length=count,
        show_percent=False,
        label="Slowing progress bar",
        fill_char=click.style("█", fg="green"),
    ) as bar:
        for item in steps:
            time.sleep(item)
            bar.update(item)


@cli.command()
@click.option("--style", default="dots", help="Spinner style to use.")
@click.option("--duration", default=3.0, type=float, help="Duration in seconds.")
def spinner(style, duration):
    """Demonstrates the loading spinner."""
    with click.spinner(f"Loading with '{style}' style", style=style):
        time.sleep(duration)

    click.echo()
    click.echo("Available spinner styles:")
    for name in click.spinner_styles():
        click.echo(f"  - {name}")


@cli.command()
def spinner_demo():
    """Demonstrates various spinner styles and colors."""
    from click._spinner import SPINNER_STYLES

    styles_to_show = ["dots", "line", "circle", "bar", "moon", "pulse"]

    click.echo("Basic spinner styles with simple coloring:")
    for style in styles_to_show:
        with click.spinner(f"Style: {style}", style=style, spinner_color="cyan"):
            time.sleep(1.5)

    click.echo()
    click.echo("Single-color styling with colorize_frames:")

    # Bold green dots
    green_dots = click.colorize_frames(SPINNER_STYLES["dots"], fg="green", bold=True)
    with click.spinner("Bold green dots", frames=green_dots):
        time.sleep(1.5)

    # Magenta italic arrows
    fancy_arrows = click.colorize_frames(SPINNER_STYLES["arrow"], fg="magenta", italic=True)
    with click.spinner("Magenta italic arrows", frames=fancy_arrows):
        time.sleep(1.5)

    click.echo()
    click.echo("Multi-color and rainbow effects:")

    # Rainbow spinner - each frame gets a different color
    rainbow_colors = ["red", "yellow", "green", "cyan", "blue", "magenta"]
    rainbow = click.colorize_frames(SPINNER_STYLES["dots"], fg=rainbow_colors)
    with click.spinner("Rainbow spinner", frames=rainbow):
        time.sleep(2)

    # RGB gradient from red to green
    gradient_colors = [
        (255, 0, 0),      # Red
        (255, 64, 0),     # Red-orange
        (255, 128, 0),    # Orange
        (255, 192, 0),    # Orange-yellow
        (255, 255, 0),    # Yellow
        (192, 255, 0),    # Yellow-green
        (128, 255, 0),    # Light green
        (0, 255, 0),      # Green
        (128, 255, 0),    # Light green
        (192, 255, 0),    # Yellow-green
        (255, 255, 0),    # Yellow
        (255, 192, 0),    # Orange-yellow
        (255, 128, 0),    # Orange
        (255, 64, 0),     # Red-orange
    ]
    gradient = click.colorize_frames(SPINNER_STYLES["bar"], fg=gradient_colors)
    with click.spinner("RGB gradient bar", frames=gradient):
        time.sleep(2)

    # Ocean colors cycling
    ocean = click.colorize_frames(
        SPINNER_STYLES["dots"],
        fg=["blue", "cyan", "bright_blue", "bright_cyan"]
    )
    with click.spinner("Ocean wave", frames=ocean):
        time.sleep(2)

    # Fire colors
    fire = click.colorize_frames(
        SPINNER_STYLES["pulse"],
        fg=["red", "yellow", "bright_red", "bright_yellow", "red", "yellow"]
    )
    with click.spinner("Fire pulse", frames=fire):
        time.sleep(2)

    click.echo()
    click.echo("Demo with label updates:")
    with click.spinner("Starting task", style="dots", spinner_color="green") as sp:
        time.sleep(1)
        sp.update("Processing data...")
        time.sleep(1)
        sp.update("Almost done...")
        time.sleep(1)

    click.echo()
    click.echo("Custom frames example:")
    with click.spinner("Custom animation", frames=["🌑", "🌒", "🌓", "🌔", "🌕", "🌖", "🌗", "🌘"]):
        time.sleep(2)


@cli.command()
@click.argument("url")
def open(url):
    """Opens a file or URL In the default application."""
    click.launch(url)


@cli.command()
@click.argument("url")
def locate(url):
    """Opens a file or URL In the default application."""
    click.launch(url, locate=True)


@cli.command()
def edit():
    """Opens an editor with some text in it."""
    MARKER = "# Everything below is ignored\n"
    message = click.edit(f"\n\n{MARKER}")
    if message is not None:
        msg = message.split(MARKER, 1)[0].rstrip("\n")
        if not msg:
            click.echo("Empty message!")
        else:
            click.echo(f"Message:\n{msg}")
    else:
        click.echo("You did not enter anything!")


@cli.command()
def clear():
    """Clears the entire screen."""
    click.clear()


@cli.command()
def pause():
    """Waits for the user to press a button."""
    click.pause()


@cli.command()
def menu():
    """Shows a simple menu."""
    menu = "main"
    while True:
        if menu == "main":
            click.echo("Main menu:")
            click.echo("  d: debug menu")
            click.echo("  q: quit")
            char = click.getchar()
            if char == "d":
                menu = "debug"
            elif char == "q":
                menu = "quit"
            else:
                click.echo("Invalid input")
        elif menu == "debug":
            click.echo("Debug menu")
            click.echo("  b: back")
            char = click.getchar()
            if char == "b":
                menu = "main"
            else:
                click.echo("Invalid input")
        elif menu == "quit":
            return

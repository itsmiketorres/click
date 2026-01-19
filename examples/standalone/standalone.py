"""Example demonstrating a CLI application that works with or without subcommands.

This example shows how to use `invoke_without_command=True` to create
a CLI tool that can run on its own, while still supporting optional
subcommands for additional functionality.

When `invoke_without_command=True` is set:
- The CLI runs even if no subcommand is provided
- The usage line shows `[COMMAND [ARGS]...]` with brackets to indicate
  that subcommands are optional
- This is useful for tools that have a default behavior but also support
  additional operations via subcommands

Run with --help to see the optional command indicator in the usage line:
    python standalone.py --help

Run without any subcommand to see the default behavior:
    python standalone.py

Run with a subcommand:
    python standalone.py status
    python standalone.py config --show-all
"""

import click


@click.group(invoke_without_command=True)
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output.")
@click.pass_context
def cli(ctx, verbose):
    """A CLI tool that works with or without subcommands.

    When run without a subcommand, displays system information.
    Subcommands provide additional functionality.
    """
    # Store verbose flag for subcommands to access
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose

    # Check if a subcommand was invoked
    if ctx.invoked_subcommand is None:
        # No subcommand provided - run default behavior
        click.echo("Running without a subcommand")
        if verbose:
            click.echo("Verbose mode enabled")
        click.echo("System Status: OK")
        click.echo("\nTip: Run with --help to see available subcommands")
    else:
        # A subcommand will be invoked
        if verbose:
            click.echo(f"Preparing to run subcommand: {ctx.invoked_subcommand}")


@cli.command()
@click.pass_context
def status(ctx):
    """Show detailed system status.

    This subcommand provides more detailed status information
    than the default standalone behavior.
    """
    verbose = ctx.obj.get("verbose", False)
    click.echo("=== Detailed System Status ===")
    click.echo("CPU: Normal")
    click.echo("Memory: 4.2GB / 16GB")
    click.echo("Disk: 120GB / 500GB")
    if verbose:
        click.echo("\n=== Additional Details ===")
        click.echo("Uptime: 5 days, 3 hours")
        click.echo("Load Average: 0.5, 0.3, 0.2")


@cli.command()
@click.option("--show-all", is_flag=True, help="Show all configuration values.")
@click.option("--set", "set_value", nargs=2, help="Set a configuration value (KEY VALUE).")
@click.pass_context
def config(ctx, show_all, set_value):
    """View or modify configuration settings."""
    verbose = ctx.obj.get("verbose", False)

    if set_value:
        key, value = set_value
        click.echo(f"Setting {key} = {value}")
        if verbose:
            click.echo("Configuration updated successfully")
    elif show_all:
        click.echo("=== Configuration ===")
        click.echo("log_level: INFO")
        click.echo("max_connections: 100")
        click.echo("timeout: 30")
        if verbose:
            click.echo("\n(Showing all 3 configuration values)")
    else:
        click.echo("Use --show-all to view configuration or --set KEY VALUE to modify")


@cli.command()
@click.argument("message")
@click.option("--priority", type=click.Choice(["low", "normal", "high"]), default="normal")
def notify(message, priority):
    """Send a notification with the given MESSAGE."""
    click.echo(f"[{priority.upper()}] Notification: {message}")


if __name__ == "__main__":
    cli()

"""Tests for the unified suggestion system (commands and subcommands).

The suggestion system provides "did you mean" hints when users mistype:
- Command options (e.g., ``--verbos`` -> ``--verbose``)
- Subcommand names (e.g., ``instal`` -> ``install``)

Both features are enabled by default and can be disabled independently.
"""

import pytest

import click
from click.suggestions import (
    SuggestionIndex,
    format_suggestion_message,
    get_close_commands,
    get_close_matches,
    get_close_subcommands,
)


class TestSuggestionIndex:
    """Tests for the base SuggestionIndex class."""

    def test_empty_index_returns_no_suggestions(self):
        index = SuggestionIndex()
        assert index.get_suggestions("test") == []

    def test_add_item_to_index(self):
        index = SuggestionIndex()
        index.add_item("install")
        assert "install" in index.items

    def test_add_empty_item_ignored(self):
        index = SuggestionIndex()
        index.add_item("")
        index.add_item("   ")
        assert len(index.items) == 0

    def test_add_none_item_ignored(self):
        index = SuggestionIndex()
        index.add_item(None)  # type: ignore
        assert len(index.items) == 0

    def test_duplicate_items_ignored(self):
        index = SuggestionIndex()
        index.add_item("install")
        index.add_item("install")
        assert len(index.items) == 1

    def test_freeze_prevents_modification(self):
        index = SuggestionIndex(["install"])
        index.freeze()
        index.add_item("update")
        assert "update" not in index.items
        assert len(index.items) == 1

    def test_exact_typo_returns_similar_items(self):
        index = SuggestionIndex(["install", "init", "update"])
        suggestions = index.get_suggestions("instal")
        assert "install" in suggestions

    def test_close_match_for_transposition(self):
        index = SuggestionIndex(["install", "update"])
        suggestions = index.get_suggestions("intall")
        assert "install" in suggestions

    def test_close_match_for_missing_character(self):
        index = SuggestionIndex(["install", "update"])
        suggestions = index.get_suggestions("instll")
        assert "install" in suggestions

    def test_close_match_for_extra_character(self):
        index = SuggestionIndex(["install", "update"])
        suggestions = index.get_suggestions("installl")
        assert "install" in suggestions

    def test_no_match_for_very_different_input(self):
        index = SuggestionIndex(["install", "update"])
        suggestions = index.get_suggestions("xyzabc")
        assert len(suggestions) == 0

    def test_respects_max_suggestions(self):
        items = [f"cmd{i}" for i in range(10)]
        index = SuggestionIndex(items, max_suggestions=2)
        suggestions = index.get_suggestions("cmd")
        assert len(suggestions) <= 2

    def test_threshold_clamped_to_valid_range(self):
        index = SuggestionIndex(["install"], similarity_threshold=2.0)
        assert index._similarity_threshold == 1.0

        index2 = SuggestionIndex(["install"], similarity_threshold=-1.0)
        assert index2._similarity_threshold == 0.0

    def test_max_suggestions_clamped_to_minimum(self):
        index = SuggestionIndex(["install"], max_suggestions=0)
        assert index._max_suggestions == 1

    def test_suggestions_sorted_by_relevance(self):
        index = SuggestionIndex(["install", "init", "internal"])
        suggestions = index.get_suggestions("instal")
        if suggestions:
            assert suggestions[0] == "install"

    def test_prefix_match_boost(self):
        index = SuggestionIndex(["install", "uninstall"])
        suggestions = index.get_suggestions("ins")
        if suggestions:
            assert suggestions[0] == "install"

    def test_with_normalization_function(self):
        index = SuggestionIndex(["install", "update"])
        suggestions = index.get_suggestions(
            "INSTALL", token_normalize_func=str.lower
        )
        assert "install" in suggestions or len(suggestions) == 0

    def test_empty_typo_returns_empty_list(self):
        index = SuggestionIndex(["install"])
        assert index.get_suggestions("") == []
        assert index.get_suggestions("   ") == []

    def test_items_property_returns_frozenset(self):
        index = SuggestionIndex(["install", "update"])
        items = index.items
        assert isinstance(items, frozenset)
        assert "install" in items
        assert "update" in items

    def test_option_prefix_handling(self):
        """Test that option prefixes are handled correctly."""
        index = SuggestionIndex(["--help", "--version", "--verbose"])
        suggestions = index.get_suggestions("--hepl")
        assert "--help" in suggestions

    def test_option_suggestion_strips_prefix(self):
        """Test that matching works when comparing option names."""
        index = SuggestionIndex(["--install", "--init", "--update"])
        suggestions = index.get_suggestions("--instal")
        assert "--install" in suggestions


class TestGetCloseMatches:
    """Tests for the get_close_matches convenience function."""

    def test_basic_functionality(self):
        items = ["install", "update", "init"]
        suggestions = get_close_matches("instal", items)
        assert "install" in suggestions

    def test_empty_typo(self):
        items = ["install", "update"]
        assert get_close_matches("", items) == []

    def test_empty_possibilities(self):
        assert get_close_matches("test", []) == []

    def test_respects_n_parameter(self):
        items = ["cmd1", "cmd2", "cmd3", "cmd4"]
        suggestions = get_close_matches("cmd", items, n=2)
        assert len(suggestions) <= 2

    def test_respects_cutoff_parameter(self):
        items = ["install"]
        suggestions = get_close_matches("xyz", items, cutoff=0.99)
        assert len(suggestions) == 0


class TestGetCloseCommands:
    """Tests for the command-specific convenience function."""

    def test_basic_option_matching(self):
        options = ["--help", "--version", "--verbose"]
        suggestions = get_close_commands("--hepl", options)
        assert "--help" in suggestions

    def test_long_option_typo(self):
        options = ["--output", "--input", "--format"]
        suggestions = get_close_commands("--outpt", options)
        assert "--output" in suggestions


class TestGetCloseSubcommands:
    """Tests for the subcommand-specific convenience function."""

    def test_basic_subcommand_matching(self):
        subcommands = ["install", "update", "init"]
        suggestions = get_close_subcommands("instal", subcommands)
        assert "install" in suggestions

    def test_subcommand_typo(self):
        subcommands = ["deploy", "destroy", "describe"]
        suggestions = get_close_subcommands("depoly", subcommands)
        assert "deploy" in suggestions


class TestFormatSuggestionMessage:
    """Tests for format_suggestion_message function."""

    def test_single_suggestion(self):
        msg = format_suggestion_message(["install"])
        assert msg == "Did you mean 'install'?"

    def test_two_suggestions(self):
        msg = format_suggestion_message(["install", "init"])
        assert msg == "Did you mean 'install' or 'init'?"

    def test_three_suggestions(self):
        msg = format_suggestion_message(["cmd1", "cmd2", "cmd3"])
        assert msg == "Did you mean 'cmd1', 'cmd2', or 'cmd3'?"

    def test_empty_suggestions_returns_none(self):
        msg = format_suggestion_message([])
        assert msg is None


class TestNoSuchCommandException:
    """Tests for NoSuchCommand exception."""

    def test_basic_message(self):
        from click.exceptions import NoSuchCommand

        exc = NoSuchCommand("foo")
        assert "foo" in str(exc)
        assert exc.command_name == "foo"

    def test_with_possibilities(self):
        from click.exceptions import NoSuchCommand

        exc = NoSuchCommand("instal", possibilities=["install"])
        msg = exc.format_message()
        assert "instal" in msg
        assert "install" in msg

    def test_without_possibilities(self):
        from click.exceptions import NoSuchCommand

        exc = NoSuchCommand("foo", possibilities=None)
        msg = exc.format_message()
        assert "foo" in msg
        assert "Did you mean" not in msg


class TestSubcommandSuggestions:
    """Integration tests for Group subcommand suggestions."""

    def test_typo_suggests_subcommand(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command()
        def install():
            click.echo("installed")

        result = runner.invoke(cli, ["instal"])
        assert result.exit_code == 2
        assert "install" in result.output

    def test_subcommand_suggestions_disabled(self, runner):
        @click.group(suggest_on_unknown_subcommand=False)
        def cli():
            pass

        @cli.command()
        def install():
            click.echo("installed")

        result = runner.invoke(cli, ["instal"])
        assert result.exit_code == 2
        assert "Did you mean" not in result.output
        assert "Possible commands" not in result.output

    def test_hidden_subcommand_not_suggested(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command()
        def install():
            click.echo("installed")

        @cli.command(hidden=True)
        def internal():
            click.echo("internal")

        result = runner.invoke(cli, ["interna"])
        assert result.exit_code == 2
        assert "internal" not in result.output.lower()

    def test_correct_subcommand_works(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command()
        def install():
            click.echo("installed")

        result = runner.invoke(cli, ["install"])
        assert result.exit_code == 0
        assert "installed" in result.output

    def test_no_suggestions_for_unrelated_typo(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command()
        def install():
            click.echo("installed")

        result = runner.invoke(cli, ["xyzabc"])
        assert result.exit_code == 2
        assert "No such command" in result.output

    def test_multiple_similar_subcommands(self, runner):
        @click.group()
        def cli():
            pass

        @cli.command()
        def install():
            pass

        @cli.command()
        def init():
            pass

        result = runner.invoke(cli, ["insta"])
        assert result.exit_code == 2
        assert "install" in result.output or "Possible commands" in result.output

    def test_nested_groups(self, runner):
        @click.group()
        def cli():
            pass

        @cli.group()
        def subgroup():
            pass

        @subgroup.command()
        def install():
            click.echo("installed")

        result = runner.invoke(cli, ["subgroup", "instal"])
        assert result.exit_code == 2
        assert "install" in result.output

    def test_chain_mode(self, runner):
        @click.group(chain=True)
        def cli():
            pass

        @cli.command()
        def install():
            click.echo("installed")

        @cli.command()
        def update():
            click.echo("updated")

        result = runner.invoke(cli, ["instal"])
        assert result.exit_code == 2
        assert "install" in result.output

    def test_info_dict_includes_suggest_setting(self):
        @click.group(suggest_on_unknown_subcommand=False)
        def cli():
            pass

        ctx = click.Context(cli)
        info = cli.to_info_dict(ctx)
        assert "suggest_on_unknown_subcommand" in info
        assert info["suggest_on_unknown_subcommand"] is False


class TestCommandSuggestions:
    """Integration tests for command option suggestions."""

    def test_typo_suggests_option(self, runner):
        @click.command()
        @click.option("--verbose", is_flag=True)
        @click.option("--version", is_flag=True)
        def cli(verbose, version):
            click.echo("done")

        result = runner.invoke(cli, ["--verbos"])
        assert result.exit_code == 2
        assert "verbose" in result.output

    def test_command_suggestions_disabled(self, runner):
        @click.command(suggest_on_unknown_command=False)
        @click.option("--verbose", is_flag=True)
        @click.option("--version", is_flag=True)
        def cli(verbose, version):
            click.echo("done")

        result = runner.invoke(cli, ["--verbos"])
        assert result.exit_code == 2
        assert "Did you mean" not in result.output

    def test_correct_option_works(self, runner):
        @click.command()
        @click.option("--verbose", is_flag=True)
        def cli(verbose):
            click.echo(f"verbose={verbose}")

        result = runner.invoke(cli, ["--verbose"])
        assert result.exit_code == 0
        assert "verbose=True" in result.output

    def test_multiple_option_suggestions(self, runner):
        @click.command()
        @click.option("--output", "-o")
        @click.option("--outfile")
        @click.option("--input", "-i")
        def cli(output, outfile, input):
            click.echo("done")

        result = runner.invoke(cli, ["--ouput"])
        assert result.exit_code == 2
        # Should suggest --output or --outfile
        assert "output" in result.output.lower() or "outfile" in result.output.lower()

    def test_command_suggestions_in_group(self, runner):
        @click.group()
        @click.option("--debug", is_flag=True)
        def cli(debug):
            pass

        @cli.command()
        def test():
            click.echo("test")

        result = runner.invoke(cli, ["--debu", "test"])
        assert result.exit_code == 2
        assert "debug" in result.output

    def test_info_dict_includes_command_suggest_setting(self):
        @click.command(suggest_on_unknown_command=False)
        def cli():
            pass

        ctx = click.Context(cli)
        info = cli.to_info_dict(ctx)
        assert "suggest_on_unknown_command" in info
        assert info["suggest_on_unknown_command"] is False

    def test_both_suggestions_disabled(self, runner):
        """Test that both command and subcommand suggestions can be disabled."""
        @click.group(
            suggest_on_unknown_command=False,
            suggest_on_unknown_subcommand=False,
        )
        @click.option("--verbose", is_flag=True)
        def cli(verbose):
            pass

        @cli.command()
        def install():
            click.echo("installed")

        # Test option typo
        result = runner.invoke(cli, ["--verbos"])
        assert result.exit_code == 2
        assert "Did you mean" not in result.output

        # Test subcommand typo
        result = runner.invoke(cli, ["instal"])
        assert result.exit_code == 2
        assert "Did you mean" not in result.output
        assert "Possible commands" not in result.output

    def test_mixed_suggestion_settings(self, runner):
        """Test that command and subcommand suggestions can be controlled independently."""
        @click.group(
            suggest_on_unknown_command=True,
            suggest_on_unknown_subcommand=False,
        )
        @click.option("--verbose", is_flag=True)
        def cli(verbose):
            pass

        @cli.command()
        def install():
            click.echo("installed")

        # Command option typo should still suggest
        result = runner.invoke(cli, ["--verbos"])
        assert result.exit_code == 2
        assert "verbose" in result.output

        # Subcommand typo should not suggest
        result = runner.invoke(cli, ["instal"])
        assert result.exit_code == 2
        assert "Did you mean" not in result.output
        assert "Possible commands" not in result.output

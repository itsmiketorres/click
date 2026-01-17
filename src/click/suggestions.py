"""
Suggestion system for providing "did you mean" hints to users when they
mistype command options or subcommand names.

This module provides a unified data structure and pattern for building
lookup tables that enable efficient matching of mistyped inputs to their
intended targets. The index is built lazily on first use to avoid overhead
when suggestions are not needed.

The suggestion system supports two types of suggestions:

1. **Command suggestions**: For mistyped options (e.g., ``--verbos`` -> ``--verbose``)
   Controlled by the ``suggest_on_unknown_command`` parameter on :class:`Command`.

2. **Subcommand suggestions**: For mistyped subcommand names (e.g., ``instal`` -> ``install``)
   Controlled by the ``suggest_on_unknown_subcommand`` parameter on :class:`Group`.

Both features are enabled by default and can be disabled independently by
setting the respective parameter to ``False``.

Example usage::

    import click

    # Both suggestions enabled (default)
    @click.group()
    @click.option('--verbose', is_flag=True)
    def cli(verbose):
        pass

    @cli.command()
    def install():
        pass

    # Disable command (option) suggestions
    @click.command(suggest_on_unknown_command=False)
    @click.option('--verbose', is_flag=True)
    def no_option_suggest(verbose):
        pass

    # Disable subcommand suggestions
    @click.group(suggest_on_unknown_subcommand=False)
    def no_subcommand_suggest():
        pass

The suggestion index uses multiple matching strategies:

1. **Prefix matching**: Fast lookup for typos that share the same prefix
2. **Length-based filtering**: Narrows candidates to similar-length strings
3. **Similarity scoring**: Uses Python's :class:`difflib.SequenceMatcher` for
   accurate similarity calculation that handles transpositions, insertions,
   and deletions

.. versionadded:: 8.2
   The suggestion system was added to provide helpful hints for both
   command options and subcommands.
"""

from __future__ import annotations

import collections.abc as cabc
import typing as t
from difflib import SequenceMatcher

if t.TYPE_CHECKING:
    from .core import Context


#: Default similarity threshold for considering an item as a potential match.
#: Value between 0.0 and 1.0 where 1.0 means exact match.
DEFAULT_SIMILARITY_THRESHOLD: float = 0.6

#: Maximum number of suggestions to return by default.
DEFAULT_MAX_SUGGESTIONS: int = 3

#: Minimum item name length to consider for suggestions.
MIN_ITEM_LENGTH: int = 1


class SuggestionIndex:
    """A data structure that indexes string items for efficient typo-tolerant
    lookups. Built lazily on first use to enable fast suggestion lookups.

    This index uses multiple strategies to find similar items:

    1. **Prefix matching**: Items are indexed by their first 1-3 characters
       for fast prefix-based lookups.
    2. **Length-based filtering**: Candidates are filtered to items within
       ±2 characters of the typo's length.
    3. **Similarity scoring**: Uses :class:`difflib.SequenceMatcher` for
       accurate similarity calculation.

    This class serves as the base for both command (option) and subcommand
    suggestions.

    :param items: Initial list of item names to index. Can be option names
        (e.g., ``--verbose``) or subcommand names (e.g., ``install``).
    :param similarity_threshold: Minimum similarity score (0.0-1.0) for a
        match to be considered. Defaults to 0.6.
    :param max_suggestions: Maximum number of suggestions to return.
        Defaults to 3.

    Example::

        index = SuggestionIndex(['--verbose', '--version', '--help'])
        suggestions = index.get_suggestions('--verbos')
        # Returns ['--verbose']

    .. versionadded:: 8.2
    """

    __slots__ = (
        "_items",
        "_similarity_threshold",
        "_max_suggestions",
        "_prefix_index",
        "_length_index",
        "_frozen",
    )

    def __init__(
        self,
        items: cabc.Iterable[str] | None = None,
        similarity_threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
        max_suggestions: int = DEFAULT_MAX_SUGGESTIONS,
    ) -> None:
        # Clamp threshold to valid range
        if not 0.0 <= similarity_threshold <= 1.0:
            similarity_threshold = max(0.0, min(1.0, similarity_threshold))

        # Ensure at least 1 suggestion
        if max_suggestions < 1:
            max_suggestions = 1

        self._items: set[str] = set()
        self._similarity_threshold = similarity_threshold
        self._max_suggestions = max_suggestions
        self._prefix_index: dict[str, set[str]] = {}
        self._length_index: dict[int, set[str]] = {}
        self._frozen = False

        if items is not None:
            for item in items:
                self.add_item(item)

    def add_item(self, name: str) -> None:
        """Add an item name to the index.

        Items added after the index is frozen are silently ignored.
        Empty strings and None values are also ignored.

        :param name: The item name to add (e.g., ``--verbose`` or ``install``).
        """
        if self._frozen:
            return

        if not name or not isinstance(name, str):
            return

        name = name.strip()
        if len(name) < MIN_ITEM_LENGTH:
            return

        if name in self._items:
            return

        self._items.add(name)
        self._index_item(name)

    def _index_item(self, name: str) -> None:
        """Build index entries for an item name.

        For options like ``--foo``, the prefix is stripped for indexing
        to improve matching accuracy.
        """
        # Strip option prefix (e.g., -- or -) for indexing
        index_name = name.lstrip("-")
        if not index_name:
            index_name = name

        # Index by prefix (first 1-3 chars) for fast prefix lookups
        for prefix_len in range(1, min(4, len(index_name) + 1)):
            prefix = index_name[:prefix_len].lower()
            if prefix not in self._prefix_index:
                self._prefix_index[prefix] = set()
            self._prefix_index[prefix].add(name)

        # Index by length for filtering candidates
        name_len = len(name)
        if name_len not in self._length_index:
            self._length_index[name_len] = set()
        self._length_index[name_len].add(name)

    def freeze(self) -> None:
        """Freeze the index to prevent further modifications.

        Once frozen, calls to :meth:`add_item` are silently ignored.
        This is useful for ensuring the index remains stable after
        initial construction.
        """
        self._frozen = True

    @property
    def items(self) -> frozenset[str]:
        """Return an immutable set of all indexed items."""
        return frozenset(self._items)

    def get_suggestions(
        self,
        typo: str,
        token_normalize_func: t.Callable[[str], str] | None = None,
    ) -> list[str]:
        """Find items that are similar to the mistyped input.

        :param typo: The mistyped item name from the user.
        :param token_normalize_func: Optional function to normalize tokens
            before comparison. This is typically the context's
            ``token_normalize_func``.
        :return: List of suggested item names, sorted by relevance
            (most similar first).
        """
        if not typo or not isinstance(typo, str):
            return []

        typo = typo.strip()
        if not typo:
            return []

        if not self._items:
            return []

        # Normalize the typo if a normalization function is provided
        normalized_typo = typo
        if token_normalize_func is not None:
            try:
                normalized_typo = token_normalize_func(typo)
            except Exception:
                normalized_typo = typo

        # Check for exact match (shouldn't happen, but defensive)
        if typo in self._items or normalized_typo in self._items:
            return []

        # Gather candidate items using multiple strategies
        candidates = self._gather_candidates(typo, normalized_typo)

        # Score and rank candidates
        scored_candidates = self._score_candidates(typo, normalized_typo, candidates)

        # Filter by threshold and return top suggestions
        filtered = [
            (name, score)
            for name, score in scored_candidates
            if score >= self._similarity_threshold
        ]

        # Sort by score descending, then alphabetically for ties
        filtered.sort(key=lambda x: (-x[1], x[0]))

        return [name for name, _ in filtered[: self._max_suggestions]]

    def _gather_candidates(self, typo: str, normalized_typo: str) -> set[str]:
        """Gather candidate items that might match the typo.

        Uses prefix matching and length-based filtering to narrow
        down the search space before scoring.
        """
        candidates: set[str] = set()

        # Strip option prefix for matching
        typo_stripped = typo.lstrip("-")
        normalized_stripped = normalized_typo.lstrip("-")

        typo_lower = (typo_stripped or typo).lower()
        normalized_lower = (normalized_stripped or normalized_typo).lower()

        # Strategy 1: Prefix matching
        for prefix_len in range(1, min(4, len(typo_lower) + 1)):
            prefix = typo_lower[:prefix_len]
            if prefix in self._prefix_index:
                candidates.update(self._prefix_index[prefix])

        # Also try with normalized typo
        if normalized_lower != typo_lower:
            for prefix_len in range(1, min(4, len(normalized_lower) + 1)):
                prefix = normalized_lower[:prefix_len]
                if prefix in self._prefix_index:
                    candidates.update(self._prefix_index[prefix])

        # Strategy 2: Length-based filtering (allow ±2 chars difference)
        typo_len = len(typo)
        for length_diff in range(-2, 3):
            target_len = typo_len + length_diff
            if target_len in self._length_index:
                candidates.update(self._length_index[target_len])

        # Strategy 3: If still no candidates, consider all items
        # (for very short inputs or unusual typos)
        if not candidates and len(self._items) <= 50:
            candidates = set(self._items)

        return candidates

    def _score_candidates(
        self,
        typo: str,
        normalized_typo: str,
        candidates: set[str],
    ) -> list[tuple[str, float]]:
        """Score candidate items by similarity to the typo.

        Uses :func:`_calculate_similarity` for base scoring and applies
        a boost for prefix matches.
        """
        scored: list[tuple[str, float]] = []

        typo_lower = typo.lower()
        normalized_lower = normalized_typo.lower()

        for candidate in candidates:
            candidate_lower = candidate.lower()

            # Calculate similarity using SequenceMatcher
            score = _calculate_similarity(typo_lower, candidate_lower)

            # Also check normalized version and take the best score
            if normalized_lower != typo_lower:
                normalized_score = _calculate_similarity(
                    normalized_lower, candidate_lower
                )
                score = max(score, normalized_score)

            # Boost score for prefix matches (strip option prefixes)
            typo_stripped = typo_lower.lstrip("-")
            candidate_stripped = candidate_lower.lstrip("-")
            if typo_stripped and candidate_stripped:
                prefix_to_check = (
                    typo_stripped[:2] if len(typo_stripped) >= 2 else typo_stripped
                )
                if candidate_stripped.startswith(prefix_to_check):
                    score = min(1.0, score + 0.1)

            scored.append((candidate, score))

        return scored


def _calculate_similarity(s1: str, s2: str) -> float:
    """Calculate similarity ratio between two strings.

    Uses Python's :class:`difflib.SequenceMatcher` which handles
    transpositions, insertions, and deletions effectively.

    :param s1: First string to compare.
    :param s2: Second string to compare.
    :return: Similarity ratio between 0.0 (completely different) and
        1.0 (identical).
    """
    if not s1 or not s2:
        return 0.0

    if s1 == s2:
        return 1.0

    matcher = SequenceMatcher(None, s1, s2)
    return matcher.ratio()


def get_close_matches(
    typo: str,
    possibilities: cabc.Iterable[str],
    n: int = DEFAULT_MAX_SUGGESTIONS,
    cutoff: float = DEFAULT_SIMILARITY_THRESHOLD,
    token_normalize_func: t.Callable[[str], str] | None = None,
) -> list[str]:
    """Find items similar to a mistyped input.

    This is a convenience function that creates a temporary
    :class:`SuggestionIndex` for one-off lookups. For repeated lookups
    against the same set of items, create a :class:`SuggestionIndex`
    directly and reuse it.

    This function is used internally by both command (option) and
    subcommand suggestion systems.

    :param typo: The mistyped item name.
    :param possibilities: Available item names to search.
    :param n: Maximum number of suggestions to return. Defaults to 3.
    :param cutoff: Minimum similarity threshold (0.0-1.0). Defaults to 0.6.
    :param token_normalize_func: Optional function to normalize tokens.
    :return: List of similar item names, sorted by relevance.

    Example::

        suggestions = get_close_matches('instal', ['install', 'update', 'init'])
        # Returns ['install']

    .. versionadded:: 8.2
    """
    if not typo or not possibilities:
        return []

    # Convert to list to allow multiple iterations if needed
    possibilities_list = (
        list(possibilities)
        if not isinstance(possibilities, (list, tuple))
        else possibilities
    )

    if not possibilities_list:
        return []

    index = SuggestionIndex(
        items=possibilities_list,
        similarity_threshold=cutoff,
        max_suggestions=n,
    )

    return index.get_suggestions(typo, token_normalize_func)


def get_close_commands(
    typo: str,
    commands: cabc.Iterable[str],
    n: int = DEFAULT_MAX_SUGGESTIONS,
    cutoff: float = DEFAULT_SIMILARITY_THRESHOLD,
    token_normalize_func: t.Callable[[str], str] | None = None,
) -> list[str]:
    """Find command options similar to a mistyped option name.

    This is a convenience wrapper around :func:`get_close_matches`
    specifically for command option suggestions.

    :param typo: The mistyped option name (e.g., ``--verbos``).
    :param commands: Available option names to search.
    :param n: Maximum number of suggestions to return. Defaults to 3.
    :param cutoff: Minimum similarity threshold (0.0-1.0). Defaults to 0.6.
    :param token_normalize_func: Optional function to normalize tokens.
    :return: List of similar option names, sorted by relevance.

    Example::

        suggestions = get_close_commands('--verbos', ['--verbose', '--version'])
        # Returns ['--verbose']

    .. versionadded:: 8.2
    """
    return get_close_matches(typo, commands, n, cutoff, token_normalize_func)


def get_close_subcommands(
    typo: str,
    subcommands: cabc.Iterable[str],
    n: int = DEFAULT_MAX_SUGGESTIONS,
    cutoff: float = DEFAULT_SIMILARITY_THRESHOLD,
    token_normalize_func: t.Callable[[str], str] | None = None,
) -> list[str]:
    """Find subcommands similar to a mistyped subcommand name.

    This is a convenience wrapper around :func:`get_close_matches`
    specifically for subcommand suggestions.

    :param typo: The mistyped subcommand name (e.g., ``instal``).
    :param subcommands: Available subcommand names to search.
    :param n: Maximum number of suggestions to return. Defaults to 3.
    :param cutoff: Minimum similarity threshold (0.0-1.0). Defaults to 0.6.
    :param token_normalize_func: Optional function to normalize tokens.
    :return: List of similar subcommand names, sorted by relevance.

    Example::

        suggestions = get_close_subcommands('instal', ['install', 'update'])
        # Returns ['install']

    .. versionadded:: 8.2
    """
    return get_close_matches(typo, subcommands, n, cutoff, token_normalize_func)


def format_suggestion_message(suggestions: cabc.Sequence[str]) -> str | None:
    """Format a user-friendly suggestion message.

    Generates grammatically correct messages based on the number of
    suggestions provided.

    :param suggestions: List of suggested item names.
    :return: Formatted message string, or ``None`` if no suggestions.

    Examples::

        format_suggestion_message(['install'])
        # Returns "Did you mean 'install'?"

        format_suggestion_message(['install', 'init'])
        # Returns "Did you mean 'install' or 'init'?"

        format_suggestion_message(['cmd1', 'cmd2', 'cmd3'])
        # Returns "Did you mean 'cmd1', 'cmd2', or 'cmd3'?"

    .. versionadded:: 8.2
    """
    if not suggestions:
        return None

    suggestions_list = list(suggestions)

    if len(suggestions_list) == 1:
        return f"Did you mean '{suggestions_list[0]}'?"

    # Multiple suggestions
    quoted = [f"'{s}'" for s in suggestions_list]
    if len(quoted) == 2:
        return f"Did you mean {quoted[0]} or {quoted[1]}?"

    # 3+ suggestions
    last = quoted[-1]
    rest = ", ".join(quoted[:-1])
    return f"Did you mean {rest}, or {last}?"


#: Type alias for command (option) suggestion index.
#: This is the same as :class:`SuggestionIndex` but provides semantic clarity.
CommandSuggestionIndex = SuggestionIndex

#: Type alias for subcommand suggestion index.
#: This is the same as :class:`SuggestionIndex` but provides semantic clarity.
SubcommandSuggestionIndex = SuggestionIndex

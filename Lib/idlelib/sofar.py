"""Local identifier rename support for IDLE editor text widgets.

This is intentionally non-semantic: rename matches NAME tokens with the same
spelling in the current file only.
"""

from dataclasses import dataclass
from io import StringIO
import keyword
import token
import tokenize
from tkinter import TclError, Text

from idlelib.config import idleConf


@dataclass(frozen=True)
class RenamePlan:
    old_name: str
    new_name: str
    ranges: tuple[tuple[str, str], ...]
    anchor_start: str
    anchor_char_offset: int

    @property
    def count(self) -> int:
        return len(self.ranges)


class LocalIdentifierRenamer:
    """Build, preview, and apply local identifier renames on a `Text` widget."""

    hit_tag = "rename_hit"
    anchor_mark = "_rename_anchor"

    def __init__(self, text: Text):
        self.text = text
        self._configure_hit_tag()

    def build_plan(self, new_name: str, index: str = "insert") -> RenamePlan:
        old_name, target_start, target_end = self._target_identifier(index)
        self._validate_new_name(new_name, old_name)

        source = self.text.get("1.0", "end-1c")
        ranges = self._collect_ranges(source, old_name)
        if not ranges:
            raise ValueError("No matching identifier occurrences were found.")

        anchor = self.text.index(f"1.0+{target_start}c")
        cursor_offset = self._index_to_offset(index)
        anchor_char_offset = max(0, min(cursor_offset - target_start, target_end - target_start))
        return RenamePlan(
            old_name=old_name,
            new_name=new_name,
            ranges=tuple(ranges),
            anchor_start=anchor,
            anchor_char_offset=anchor_char_offset,
        )

    def highlight(self, plan: RenamePlan) -> None:
        self.clear_highlight()
        for start, end in plan.ranges:
            self.text.tag_add(self.hit_tag, start, end)

    def clear_highlight(self) -> None:
        self.text.tag_remove(self.hit_tag, "1.0", "end")

    def apply(self, plan: RenamePlan) -> int:
        text = self.text
        text.mark_set(self.anchor_mark, plan.anchor_start)
        text.mark_gravity(self.anchor_mark, "left")

        text.undo_block_start()
        try:
            for start, end in reversed(plan.ranges):
                text.delete(start, end)
                text.insert(start, plan.new_name)
        finally:
            text.undo_block_stop()

        cursor = min(plan.anchor_char_offset, len(plan.new_name))
        text.mark_set("insert", f"{self.anchor_mark}+{cursor}c")
        text.mark_unset(self.anchor_mark)
        self.clear_highlight()
        text.see("insert")
        return plan.count

    def _target_identifier(self, index: str) -> tuple[str, int, int]:
        source = self.text.get("1.0", "end-1c")
        if not source:
            raise ValueError("Place the cursor on an identifier to rename.")

        offset = self._index_to_offset(index)
        token_at_cursor = self._name_token_at_offset(source, offset)
        if token_at_cursor is None and offset > 0:
            token_at_cursor = self._name_token_at_offset(source, offset - 1)
        if token_at_cursor is None:
            raise ValueError(
                "Rename Local Identifier works only on identifiers, not on "
                "operators, whitespace, strings, or comments."
            )
        return token_at_cursor

    def _collect_ranges(self, source: str, name: str) -> list[tuple[str, str]]:
        line_starts = self._line_starts(source)
        ranges = []
        for tok in self._iter_tokens(source):
            if tok.type != token.NAME or tok.string != name:
                continue
            if keyword.iskeyword(tok.string):
                continue

            start_offset = self._linecol_to_offset(tok.start, line_starts)
            end_offset = self._linecol_to_offset(tok.end, line_starts)
            start = self.text.index(f"1.0+{start_offset}c")
            end = self.text.index(f"1.0+{end_offset}c")
            ranges.append((start, end))
        return ranges

    def _name_token_at_offset(self, source: str, offset: int) -> tuple[str, int, int] | None:
        if offset < 0 or offset > len(source):
            return None

        line_starts = self._line_starts(source)
        for tok in self._iter_tokens(source):
            if tok.type != token.NAME or keyword.iskeyword(tok.string):
                continue
            start = self._linecol_to_offset(tok.start, line_starts)
            end = self._linecol_to_offset(tok.end, line_starts)
            if start <= offset < end:
                return tok.string, start, end
        return None

    def _index_to_offset(self, index: str) -> int:
        try:
            return int(self.text.count("1.0", self.text.index(index), "chars")[0])
        except TclError as exc:
            raise ValueError("Invalid cursor location for rename.") from exc

    @staticmethod
    def _line_starts(source: str) -> list[int]:
        starts = [0]
        for idx, char in enumerate(source):
            if char == "\n":
                starts.append(idx + 1)
        return starts

    @staticmethod
    def _linecol_to_offset(linecol: tuple[int, int], starts: list[int]) -> int:
        line, col = linecol
        return starts[line - 1] + col

    @staticmethod
    def _iter_tokens(source: str):
        try:
            yield from tokenize.generate_tokens(StringIO(source).readline)
        except tokenize.TokenError:
            return

    @staticmethod
    def _validate_new_name(new_name: str, old_name: str) -> None:
        if new_name is None:
            raise ValueError("Rename cancelled.")
        if not new_name:
            raise ValueError("New name cannot be empty.")
        if new_name != new_name.strip():
            raise ValueError("New name cannot contain leading or trailing spaces.")
        if not new_name.isidentifier():
            raise ValueError("New name must be a valid Python identifier.")
        if keyword.iskeyword(new_name):
            raise ValueError("New name cannot be a Python keyword.")
        if new_name == old_name:
            raise ValueError("New name must be different from the current name.")

    def _configure_hit_tag(self) -> None:
        theme = idleConf.CurrentTheme()
        self.text.tag_config(self.hit_tag, **idleConf.GetHighlight(theme, "hit"))


def rename(editwin):
    LocalIdentifierRenamer(editwin.text)











pyshel.py


    rmenu_specs = [
        ("Cut", "<<cut>>", "rmenu_check_cut"),
        ("Copy", "<<copy>>", "rmenu_check_copy"),
        ("Paste", "<<paste>>", "rmenu_check_paste"),
        ("Rename Local Identifier in File", "<<rename-identifier>>", None),
        (None, None, None),
        ("Set Breakpoint", "<<set-breakpoint>>", None),
        ("Clear Breakpoint", "<<clear-breakpoint>>", None)
    ]




mainmneu.py
142;

        text.bind("<<find>>", self.find_event)
        text.bind("<<find-again>>", self.find_again_event)
        text.bind("<<find-in-files>>", self.find_in_files_event)
        text.bind("<<find-selection>>", self.find_selection_event)
        text.bind("<<replace>>", self.replace_event)
        text.bind("<<rename-identifier>>", self.rename_identifier_event)
        text.bind("<<rename-local-identifier-in-file>>", self.rename_identifier_event)
   

line 685:    def rename_identifier_event(self, event):
        rename.rename(self)
        return "break"




I am trying to add the following two features:
Required Features
Add Edit → Rename Local Identifier in File… in the menu options
Add Rename Local Identifier in File in the context menu (accessed by CTRL-CLICK or a right click)

It should have the following capabiliteis too:
Rename Local Identifier must be undoable in a single undo.

If triggered on an invalid symbol (operators, whitespace, tabs, strings, comments, etc.), show an error popup.

If triggered on a valid symbol:

Prompt for the new name.

Show the number of replacements before confirmation.

Highlight all affected instances before final confirmation.

After confirmation:

Rename all instances.

Keep the cursor on the original symbol.

Make the entire rename undoable in one undo action.

Remeber that this new feature is: Similar to VS Code’s Rename Symbol:

Blocks renames in strings and comments.

Blocks renames of operators.

Unlike VS Code, this is not semantic.

No scope awareness.

No shadowing protection.

No import awareness.

No closure/capture tracking.

No global/nonlocal validation.

No cross-file updates.

No inheritance/override handling.

No attribute vs variable distinction.

Includes extras VS Code doesn’t:

Shows number of symbols being renamed.

(Other UI-focused enhancements as specified.)




before writting any code, list out all the files that might needs to be changed. give me a short summary on what might i need to put on each file. 
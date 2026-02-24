"""Rename Local Identifier in File for IDLE.

Provides a context-aware rename tool that renames all occurrences of a
Python identifier in the current file, while ignoring identifiers inside
strings and comments.
"""

import re
import string

from tkinter import messagebox
from tkinter.simpledialog import askstring


IDENTCHARS = string.ascii_letters + string.digits + "_"

# Tags applied by the colorizer that indicate non-code regions.
NON_CODE_TAGS = frozenset({"COMMENT", "STRING"})

# Tag used for highlighting occurrences before confirmation.
HIGHLIGHT_TAG = "rename_highlight"


def rename_identifier(editwin):
    """Entry point: rename the identifier under the cursor.

    Called from EditorWindow.rename_identifier_event.
    """
    text = editwin.text

    # --- 1. Get the word under the cursor ---
    cursor = text.index("insert")
    old_name = _get_identifier_at_cursor(text, cursor)

    # --- 2. Validate the word ---
    if not old_name or not old_name.isidentifier():
        messagebox.showerror(
            "Rename Error",
            "The symbol under the cursor is not a valid identifier.\n"
            "Place the cursor on a variable, function, or class name.",
            parent=text,
        )
        return

    # --- 3. Check that cursor is not inside a string or comment ---
    tags_at_cursor = set(text.tag_names(cursor))
    if tags_at_cursor & NON_CODE_TAGS:
        messagebox.showerror(
            "Rename Error",
            "Cannot rename identifiers inside strings or comments.",
            parent=text,
        )
        return

    # --- 4. Find all code occurrences (not in strings/comments) ---
    occurrences = _find_code_occurrences(text, old_name)

    if not occurrences:
        messagebox.showinfo(
            "Rename",
            f"No renamable occurrences of '{old_name}' found.",
            parent=text,
        )
        return

    # --- 5. Highlight all matches ---
    _highlight_occurrences(text, occurrences)

    # --- 6. Prompt user for new name ---
    new_name = askstring(
        "Rename Local Identifier in File",
        f"Rename {len(occurrences)} occurrence(s) of '{old_name}' to:",
        initialvalue=old_name,
        parent=text,
    )

    # --- 7. Validate new name ---
    if not new_name or new_name == old_name:
        _clear_highlights(text)
        return

    if not new_name.isidentifier():
        _clear_highlights(text)
        messagebox.showerror(
            "Rename Error",
            f"'{new_name}' is not a valid Python identifier.",
            parent=text,
        )
        return

    # --- 8. Perform replacement (bottom-to-top, inside undo block) ---
    # Save cursor position as line.col for later restoration.
    cursor_line, cursor_col = map(int, cursor.split("."))

    text.undo_block_start()
    try:
        # Process in reverse order so earlier indices remain valid.
        for start_idx, end_idx in reversed(occurrences):
            text.delete(start_idx, end_idx)
            text.insert(start_idx, new_name)
    finally:
        text.undo_block_stop()

    # --- 9. Restore cursor ---
    # Find the occurrence on the same line near the same column.
    new_occurrences = _find_code_occurrences(text, new_name)
    best_pos = f"{cursor_line}.{cursor_col}"
    for start_idx, end_idx in new_occurrences:
        s_line, s_col = map(int, text.index(start_idx).split("."))
        if s_line == cursor_line:
            best_pos = start_idx
            break
    text.mark_set("insert", best_pos)
    text.see("insert")

    # --- 10. Clean up highlights ---
    _clear_highlights(text)


def _get_identifier_at_cursor(text, cursor):
    """Return the identifier (word) at the given cursor position.

    Uses Tk's word boundary detection, then verifies the result
    is a valid identifier.
    """
    # Get the character at cursor.
    char = text.get(cursor)
    if not char or char not in IDENTCHARS:
        return ""

    word_start = text.index("insert wordstart")
    word_end = text.index("insert wordend")
    word = text.get(word_start, word_end)
    return word.strip()


def _find_code_occurrences(text, name):
    """Find all whole-word occurrences of `name` that are in code.

    Returns a list of (start_index, end_index) string pairs,
    each a Tk text index like "1.5".  Occurrences inside COMMENT
    or STRING tags are excluded.
    """
    occurrences = []
    content = text.get("1.0", "end-1c")
    pattern = re.compile(r"\b" + re.escape(name) + r"\b")

    for match in pattern.finditer(content):
        # Convert string offset to line.col index.
        start_offset = match.start()
        start_idx = _offset_to_index(content, start_offset)
        end_idx = _offset_to_index(content, match.end())

        # Check that the occurrence is not inside a string or comment.
        tags = set(text.tag_names(start_idx))
        if tags & NON_CODE_TAGS:
            continue

        occurrences.append((start_idx, end_idx))

    return occurrences


def _offset_to_index(content, offset):
    """Convert a character offset in `content` to a Tk "line.col" index."""
    line = content[:offset].count("\n") + 1
    col = offset - (content.rfind("\n", 0, offset) + 1)
    return f"{line}.{col}"


def _highlight_occurrences(text, occurrences):
    """Add the rename_highlight tag to all occurrence ranges."""
    text.tag_configure(
        HIGHLIGHT_TAG,
        background="#FFFF00",  # Yellow highlight
        foreground="#000000",
    )
    for start_idx, end_idx in occurrences:
        text.tag_add(HIGHLIGHT_TAG, start_idx, end_idx)


def _clear_highlights(text):
    """Remove all rename highlight tags."""
    text.tag_remove(HIGHLIGHT_TAG, "1.0", "end")


if __name__ == "__main__":
    from unittest import main
    main("idlelib.idle_test.test_rename", verbosity=2)

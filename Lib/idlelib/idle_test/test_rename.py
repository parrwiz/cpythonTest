"""Test rename module (rename local identifier in file)."""

import unittest
from unittest.mock import patch, MagicMock
from test.support import requires
from tkinter import Tk, Text

from idlelib import rename
from idlelib.editor import EditorWindow


class MockEditWin:
    """Minimal mock of EditorWindow for testing rename logic."""

    def __init__(self, root, content=""):
        self.text = Text(root)
        if content:
            self.text.insert("1.0", content)
        # Add a no-op undo_block_start/stop so rename works.
        self.text.undo_block_start = lambda: None
        self.text.undo_block_stop = lambda: None


class GetIdentifierAtCursorTest(unittest.TestCase):
    """Test _get_identifier_at_cursor helper."""

    @classmethod
    def setUpClass(cls):
        requires("gui")
        cls.root = Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.update_idletasks()
        for id in cls.root.tk.call("after", "info"):
            cls.root.after_cancel(id)
        cls.root.destroy()
        del cls.root

    def test_identifier(self):
        text = Text(self.root)
        text.insert("1.0", "hello world")
        text.mark_set("insert", "1.0")
        result = rename._get_identifier_at_cursor(text, "1.0")
        self.assertEqual(result, "hello")

    def test_not_identifier(self):
        text = Text(self.root)
        text.insert("1.0", "x = 10")
        text.mark_set("insert", "1.2")  # on the '='
        result = rename._get_identifier_at_cursor(text, "1.2")
        self.assertEqual(result, "")

    def test_whitespace(self):
        text = Text(self.root)
        text.insert("1.0", "  x")
        text.mark_set("insert", "1.0")  # on a space
        result = rename._get_identifier_at_cursor(text, "1.0")
        self.assertEqual(result, "")


class OffsetToIndexTest(unittest.TestCase):
    """Test _offset_to_index helper."""

    def test_first_line(self):
        content = "hello world"
        self.assertEqual(rename._offset_to_index(content, 0), "1.0")
        self.assertEqual(rename._offset_to_index(content, 6), "1.6")

    def test_multiline(self):
        content = "line1\nline2\nline3"
        self.assertEqual(rename._offset_to_index(content, 0), "1.0")
        self.assertEqual(rename._offset_to_index(content, 6), "2.0")
        self.assertEqual(rename._offset_to_index(content, 12), "3.0")
        self.assertEqual(rename._offset_to_index(content, 14), "3.2")


class FindCodeOccurrencesTest(unittest.TestCase):
    """Test _find_code_occurrences to ensure exact matching."""

    @classmethod
    def setUpClass(cls):
        requires("gui")
        cls.root = Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.update_idletasks()
        for id in cls.root.tk.call("after", "info"):
            cls.root.after_cancel(id)
        cls.root.destroy()
        del cls.root

    def test_exact_match_only(self):
        """'foo' should match 'foo' but not 'foobar' or 'foo_bar'."""
        text = Text(self.root)
        text.insert("1.0", "foo = foobar + foo_bar + foo")
        occurrences = rename._find_code_occurrences(text, "foo")
        # Should find 'foo' at position 1.0 and at the end, not foobar or foo_bar.
        self.assertEqual(len(occurrences), 2)

    def test_no_matches(self):
        text = Text(self.root)
        text.insert("1.0", "bar = baz")
        occurrences = rename._find_code_occurrences(text, "foo")
        self.assertEqual(len(occurrences), 0)

    def test_skips_string_tags(self):
        """Occurrences with STRING tag should be skipped."""
        text = Text(self.root)
        text.insert("1.0", 'foo = "foo"')
        # Simulate the colorizer's STRING tag on the string literal.
        text.tag_add("STRING", "1.6", "1.11")
        occurrences = rename._find_code_occurrences(text, "foo")
        # Only the first `foo` should match (position 1.0), not the one in string.
        self.assertEqual(len(occurrences), 1)
        self.assertEqual(occurrences[0][0], "1.0")

    def test_skips_comment_tags(self):
        """Occurrences with COMMENT tag should be skipped."""
        text = Text(self.root)
        text.insert("1.0", "foo = 1  # foo is a var")
        # Simulate the colorizer's COMMENT tag on the comment.
        text.tag_add("COMMENT", "1.9", "1.end")
        occurrences = rename._find_code_occurrences(text, "foo")
        self.assertEqual(len(occurrences), 1)
        self.assertEqual(occurrences[0][0], "1.0")


class HighlightTest(unittest.TestCase):
    """Test highlight/clear functions."""

    @classmethod
    def setUpClass(cls):
        requires("gui")
        cls.root = Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.update_idletasks()
        for id in cls.root.tk.call("after", "info"):
            cls.root.after_cancel(id)
        cls.root.destroy()
        del cls.root

    def test_highlight_and_clear(self):
        text = Text(self.root)
        text.insert("1.0", "foo bar foo")
        occurrences = [("1.0", "1.3"), ("1.8", "1.11")]
        rename._highlight_occurrences(text, occurrences)
        # Check that the tag exists.
        ranges = text.tag_ranges(rename.HIGHLIGHT_TAG)
        self.assertTrue(len(ranges) > 0)
        # Clear and verify.
        rename._clear_highlights(text)
        ranges = text.tag_ranges(rename.HIGHLIGHT_TAG)
        self.assertEqual(len(ranges), 0)


class RenameIdentifierTest(unittest.TestCase):
    """Integration-style tests for rename_identifier."""

    @classmethod
    def setUpClass(cls):
        requires("gui")
        cls.root = Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.update_idletasks()
        for id in cls.root.tk.call("after", "info"):
            cls.root.after_cancel(id)
        cls.root.destroy()
        del cls.root

    @patch("idlelib.rename.messagebox")
    def test_invalid_symbol_shows_error(self, mock_msgbox):
        """Cursor on '=' should show error."""
        ew = MockEditWin(self.root, "x = 10")
        ew.text.mark_set("insert", "1.2")
        rename.rename_identifier(ew)
        mock_msgbox.showerror.assert_called_once()
        self.assertIn("not a valid identifier",
                      mock_msgbox.showerror.call_args[1].get("message", "")
                      or mock_msgbox.showerror.call_args[0][1])

    @patch("idlelib.rename.messagebox")
    def test_cursor_in_string_shows_error(self, mock_msgbox):
        """Cursor inside a STRING tag should show error."""
        ew = MockEditWin(self.root, '"hello"')
        ew.text.tag_add("STRING", "1.0", "1.7")
        ew.text.mark_set("insert", "1.1")
        rename.rename_identifier(ew)
        mock_msgbox.showerror.assert_called_once()
        self.assertIn("strings or comments",
                      mock_msgbox.showerror.call_args[1].get("message", "")
                      or mock_msgbox.showerror.call_args[0][1])

    @patch("idlelib.rename.messagebox")
    def test_cursor_in_comment_shows_error(self, mock_msgbox):
        """Cursor inside a COMMENT tag should show error."""
        ew = MockEditWin(self.root, "# comment")
        ew.text.tag_add("COMMENT", "1.0", "1.9")
        ew.text.mark_set("insert", "1.2")
        rename.rename_identifier(ew)
        mock_msgbox.showerror.assert_called_once()
        self.assertIn("strings or comments",
                      mock_msgbox.showerror.call_args[1].get("message", "")
                      or mock_msgbox.showerror.call_args[0][1])

    @patch("idlelib.rename.askstring", return_value="y")
    @patch("idlelib.rename.messagebox")
    def test_successful_rename(self, mock_msgbox, mock_ask):
        """Test that all code occurrences are renamed."""
        ew = MockEditWin(self.root, "x = 10\ny = x + 5\nprint(x)")
        ew.text.mark_set("insert", "1.0")
        rename.rename_identifier(ew)
        result = ew.text.get("1.0", "end-1c")
        self.assertIn("y = 10", result)
        self.assertIn("y = y + 5", result)
        self.assertIn("print(y)", result)
        mock_msgbox.showerror.assert_not_called()

    @patch("idlelib.rename.askstring", return_value="z")
    @patch("idlelib.rename.messagebox")
    def test_rename_preserves_strings(self, mock_msgbox, mock_ask):
        """Identifiers in strings should NOT be renamed."""
        ew = MockEditWin(self.root, 'x = 10\nname = "x"\nprint(x)')
        ew.text.tag_add("STRING", "2.7", "2.10")
        ew.text.mark_set("insert", "1.0")
        rename.rename_identifier(ew)
        result = ew.text.get("1.0", "end-1c")
        self.assertIn("z = 10", result)
        self.assertIn('"x"', result)  # String should be preserved.
        self.assertIn("print(z)", result)

    @patch("idlelib.rename.askstring", return_value="z")
    @patch("idlelib.rename.messagebox")
    def test_rename_preserves_comments(self, mock_msgbox, mock_ask):
        """Identifiers in comments should NOT be renamed."""
        ew = MockEditWin(self.root, "x = 10  # x is a var\nprint(x)")
        ew.text.tag_add("COMMENT", "1.8", "1.end")
        ew.text.mark_set("insert", "1.0")
        rename.rename_identifier(ew)
        result = ew.text.get("1.0", "end-1c")
        self.assertIn("z = 10", result)
        self.assertIn("# x is a var", result)  # Comment preserved.
        self.assertIn("print(z)", result)

    @patch("idlelib.rename.askstring", return_value="z")
    @patch("idlelib.rename.messagebox")
    def test_no_partial_rename(self, mock_msgbox, mock_ask):
        """Renaming 'foo' should not affect 'foobar'."""
        ew = MockEditWin(self.root, "foo = 1\nfoobar = 2\nprint(foo)")
        ew.text.mark_set("insert", "1.0")
        rename.rename_identifier(ew)
        result = ew.text.get("1.0", "end-1c")
        self.assertIn("z = 1", result)
        self.assertIn("foobar = 2", result)  # Not touched.
        self.assertIn("print(z)", result)

    @patch("idlelib.rename.askstring", return_value=None)
    @patch("idlelib.rename.messagebox")
    def test_cancel_does_nothing(self, mock_msgbox, mock_ask):
        """Canceling the dialog should leave text unchanged."""
        original = "x = 10\nprint(x)"
        ew = MockEditWin(self.root, original)
        ew.text.mark_set("insert", "1.0")
        rename.rename_identifier(ew)
        result = ew.text.get("1.0", "end-1c")
        self.assertEqual(result, original)

    @patch("idlelib.rename.askstring", return_value="123bad")
    @patch("idlelib.rename.messagebox")
    def test_invalid_new_name(self, mock_msgbox, mock_ask):
        """Invalid new name should show error."""
        ew = MockEditWin(self.root, "x = 10")
        ew.text.mark_set("insert", "1.0")
        rename.rename_identifier(ew)
        mock_msgbox.showerror.assert_called_once()
        self.assertIn("not a valid Python identifier",
                      mock_msgbox.showerror.call_args[1].get("message", "")
                      or mock_msgbox.showerror.call_args[0][1])

    @patch("idlelib.rename.messagebox")
    def test_whitespace_shows_error(self, mock_msgbox):
        """Cursor on whitespace should show error."""
        ew = MockEditWin(self.root, "x = 10")
        ew.text.mark_set("insert", "1.1")  # On the space
        rename.rename_identifier(ew)
        mock_msgbox.showerror.assert_called_once()


class MenuEntryTest(unittest.TestCase):
    """Test that the menu entry exists."""

    def test_rename_in_edit_menu(self):
        """Verify the rename entry is in the edit menu definitions."""
        from idlelib.mainmenu import menudefs
        edit_menu = None
        for name, items in menudefs:
            if name == "edit":
                edit_menu = items
                break
        self.assertIsNotNone(edit_menu)
        labels = [item[0] if item else None for item in edit_menu]
        self.assertIn("Rename Local Identifier in File...", labels)


class ContextMenuTest(unittest.TestCase):
    """Test that the context menu entry exists."""

    def test_rename_in_rmenu_specs(self):
        """Verify the rename entry is in PyShellEditorWindow rmenu_specs."""
        from idlelib.pyshell import PyShellEditorWindow
        labels = [item[0] for item in PyShellEditorWindow.rmenu_specs
                  if item[0] is not None]
        self.assertIn("Rename Local Identifier in File", labels)


if __name__ == "__main__":
    unittest.main(verbosity=2)

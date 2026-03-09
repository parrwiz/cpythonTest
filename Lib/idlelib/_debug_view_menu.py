"""Test if macOS Tk has issues with 'view' named menu."""
import tkinter as tk

root = tk.Tk()
mbar = tk.Menu(root)
root.config(menu=mbar)

# Create menus like IDLE does
file_menu = tk.Menu(mbar, name='file', tearoff=0)
mbar.add_cascade(label='File', menu=file_menu)
file_menu.add_command(label='New File')

edit_menu = tk.Menu(mbar, name='edit', tearoff=0)
mbar.add_cascade(label='Edit', menu=edit_menu)
edit_menu.add_command(label='Undo')

options_menu = tk.Menu(mbar, name='options', tearoff=0)
mbar.add_cascade(label='Options', menu=options_menu)
options_menu.add_command(label='Settings')

view_menu = tk.Menu(mbar, name='view', tearoff=0)
mbar.add_cascade(label='View', menu=view_menu)
view_menu.add_command(label='Split Editor')
view_menu.add_command(label='Close Split')

# Check
end_idx = view_menu.index('end')
print(f"View menu end index: {end_idx}")
if end_idx is not None:
    for i in range(end_idx + 1):
        print(f"  Item {i}: {view_menu.entrycget(i, 'label')}")
else:
    print("  View menu is EMPTY!")

root.after(2000, root.destroy)  # Auto-close after 2 seconds
root.mainloop()

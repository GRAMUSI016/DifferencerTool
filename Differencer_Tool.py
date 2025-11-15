import json
import difflib
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from deepdiff import DeepDiff
import pprint
 
# ----------------- JSON Loader -----------------
def load_json_file(path):
    """Load JSON from file and return (data, error_message_or_None)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f), None
    except json.JSONDecodeError as e:
        # File opened but content is not valid JSON
        return (
            None,
            f"File '{path}' does not contain valid JSON.\n"
            f"Please provide valid JSON.\n\nDetails: {e}"
        )
    except FileNotFoundError:
        return None, f"File not found: {path}"
    except Exception as e:
        # Any other unexpected error
        return None, f"Error while reading file '{path}': {e}"
 
 
def get_json_from_text_or_file(text_widget, entry_widget, side_name):
    """
    Try to get JSON from the text box.
    If text box is empty, try to load from file path in entry.
    """
    text = text_widget.get("1.0", tk.END).strip()
 
    # 1) If user has typed/pasted JSON in text box, use that
    if text:
        try:
            return json.loads(text), None
        except json.JSONDecodeError as e:
            # Invalid JSON typed in the text area
            return (
                None,
                f"{side_name} JSON in text area is invalid.\n"
                f"Please provide valid JSON.\n\nDetails: {e}"
            )
        except Exception as e:
            # Any other unexpected error
            return (
                None,
                f"Unexpected error while parsing {side_name} JSON text:\n{e}"
            )
 
    # 2) Else, try file path
    path = entry_widget.get().strip()
    if not path:
        return None, f"{side_name} JSON text is empty and no file selected."
 
    json_data, err = load_json_file(path)
    if err:
        # Attach side name for clarity
        return None, f"{side_name} - {err}"
    return json_data, None
 
 
# ----------------- File Select + Auto Load -----------------
def select_file(entry, text_widget):
    path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")])
    if not path:
        # User cancelled file dialog -> do nothing
        return
 
    # Put path into the entry
    entry.delete(0, tk.END)
    entry.insert(0, path)
 
    # Auto-load JSON into the text widget
    json_data, err = load_json_file(path)
    if err:
        messagebox.showerror("Invalid JSON", err)
        return
 
    text_widget.delete("1.0", tk.END)
    text_widget.insert(tk.END, json.dumps(json_data, indent=4))
 
 
# ----------------- Highlight line-by-line differences -----------------
def highlight_line_diffs(json1_str, json2_str):
    # clear previous tags
    for tag in ("left_only", "right_only"):
        text_left.tag_remove(tag, "1.0", tk.END)
        text_right.tag_remove(tag, "1.0", tk.END)
 
    lines1 = json1_str.splitlines()
    lines2 = json2_str.splitlines()
 
    sm = difflib.SequenceMatcher(None, lines1, lines2)
 
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
 
        if tag in ("replace", "delete"):
            # lines only on the left / changed on left
            for idx in range(i1 + 1, i2 + 1):
                text_left.tag_add("left_only", f"{idx}.0", f"{idx}.end")
 
        if tag in ("replace", "insert"):
            # lines only on the right / changed on right
            for idx in range(j1 + 1, j2 + 1):
                text_right.tag_add("right_only", f"{idx}.0", f"{idx}.end")
 
 
# ----------------- Compare Logic -----------------
def compare_json_files():
    try:
        # Get JSON from left side
        json1, err1 = get_json_from_text_or_file(text_left, entry_file1, "Left")
        # Get JSON from right side
        json2, err2 = get_json_from_text_or_file(text_right, entry_file2, "Right")
    except Exception as e:
        # Catch unexpected errors before even comparing
        messagebox.showerror("Unexpected Error", f"Error while reading inputs:\n{e}")
        return
 
    # If either side has an error (invalid or missing JSON)
    if err1 or err2:
        error_msg = "\n\n".join(msg for msg in (err1, err2) if msg)
        messagebox.showerror("Invalid JSON", error_msg)
        return
 
    # At this point, both json1 and json2 are valid JSON objects (any JSON type)
    try:
        # Pretty-print JSON back into both panes (so line numbers match)
        json1_str = json.dumps(json1, indent=2, sort_keys=True)
        json2_str = json.dumps(json2, indent=2, sort_keys=True)
 
        text_left.delete("1.0", tk.END)
        text_left.insert(tk.END, json1_str)
 
        text_right.delete("1.0", tk.END)
        text_right.insert(tk.END, json2_str)
 
        # DeepDiff for counts
        diff = DeepDiff(json1, json2, verbose_level=2)
    except Exception as e:
        # Any error while formatting or diffing
        messagebox.showerror("Compare Error", f"An error occurred while comparing JSON:\n{e}")
        return
 
    # No differences
    if not diff:
        lbl_diff_count.config(text="Found 0 differences")
        missing_var.set("0 missing properties")
        types_var.set("0 incorrect types")
        unequal_var.set("0 unequal values")
 
        text_output.config(state=tk.NORMAL)
        text_output.delete("1.0", tk.END)
        text_output.insert(tk.END, "No differences found. JSONs are identical.")
        text_output.config(state=tk.DISABLED)
 
        highlight_line_diffs(json1_str, json2_str)
        messagebox.showinfo("Result", "No differences found.")
        return
 
    # If there are differences, calculate counts
    dict_added = diff.get("dictionary_item_added", {})
    dict_removed = diff.get("dictionary_item_removed", {})
    missing_count = len(dict_added) + len(dict_removed)
 
    type_changes = diff.get("type_changes", {})
    type_count = len(type_changes)
 
    values_changed = diff.get("values_changed", {})
    unequal_count = len(values_changed)
 
    total_diffs = 0
    for v in diff.values():
        if isinstance(v, (dict, list, set)):
            total_diffs += len(v)
        else:
            total_diffs += 1
 
    lbl_diff_count.config(text=f"Found {total_diffs} differences")
    missing_var.set(f"{missing_count} missing properties")
    types_var.set(f"{type_count} incorrect types")
    unequal_var.set(f"{unequal_count} unequal values")
 
    text_output.config(state=tk.NORMAL)
    text_output.delete(1.0, tk.END)
    text_output.insert(tk.END, pprint.pformat(diff, indent=2))
    text_output.config(state=tk.DISABLED)
 
    highlight_line_diffs(json1_str, json2_str)
 
 
# =======================================================
# UI
# =======================================================
root = tk.Tk()
root.title("JSON Diff Tool")
root.geometry("1500x900")
 
# ---------------- HEADER ----------------
frame_header = tk.Frame(root, pady=10)
frame_header.pack(fill=tk.X)
 
tk.Label(frame_header, text="JSON Diff", font=("Arial", 28, "bold")).pack(anchor="w")
 
lbl_diff_count = tk.Label(
    frame_header,
    text="Found 0 differences",
    font=("Arial", 16),
    bg="#eef",
    padx=10,
    pady=5,
    relief=tk.SOLID
)
lbl_diff_count.pack(anchor="w", pady=10)
 
frame_filters = tk.Frame(frame_header)
frame_filters.pack(anchor="w", pady=5)
 
missing_var = tk.StringVar(value="missing properties")
types_var = tk.StringVar(value="incorrect types")
unequal_var = tk.StringVar(value="unequal values")
 
tk.Checkbutton(frame_filters, textvariable=missing_var).pack(side=tk.LEFT, padx=10)
tk.Checkbutton(frame_filters, textvariable=types_var).pack(side=tk.LEFT, padx=10)
tk.Checkbutton(frame_filters, textvariable=unequal_var).pack(side=tk.LEFT, padx=10)
 
# ---------------- MAIN SIDE-BY-SIDE VIEW ----------------
frame_main = tk.Frame(root)
frame_main.pack(fill=tk.BOTH, expand=True, padx=10)
 
# Make columns 0 and 2 share space equally, middle column fixed
frame_main.columnconfigure(0, weight=1, uniform="jsoncols")
frame_main.columnconfigure(1, weight=0)
frame_main.columnconfigure(2, weight=1, uniform="jsoncols")
frame_main.rowconfigure(0, weight=1)
 
# ---- Left JSON ----
frame_left = tk.Frame(frame_main)
frame_left.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
 
tk.Label(frame_left, text="Left JSON", font=("Arial", 14, "bold")).pack(anchor="w")
 
text_left = scrolledtext.ScrolledText(frame_left, font=("Consolas", 12), wrap=tk.NONE)
text_left.pack(fill=tk.BOTH, expand=True)
 
entry_file1 = tk.Entry(frame_left)
entry_file1.pack(fill=tk.X, pady=4)
 
tk.Button(
    frame_left,
    text="Load File",
    command=lambda: select_file(entry_file1, text_left)
).pack(anchor="w")
 
# ---- Middle Compare ----
frame_middle = tk.Frame(frame_main, padx=20)
frame_middle.grid(row=0, column=1, sticky="ns")
 
tk.Button(
    frame_middle,
    text="Compare",
    font=("Arial", 12),
    command=compare_json_files
).pack(pady=20)
 
tk.Label(
    frame_middle,
    text="Both sides should be valid JSON",
    font=("Arial", 11),
    relief=tk.GROOVE,
    padx=10,
    pady=10
).pack(pady=20)
 
# ---- Right JSON ----
frame_right = tk.Frame(frame_main)
frame_right.grid(row=0, column=2, sticky="nsew", padx=(5, 0))
 
tk.Label(frame_right, text="Right JSON", font=("Arial", 14, "bold")).pack(anchor="w")
 
text_right = scrolledtext.ScrolledText(frame_right, font=("Consolas", 12), wrap=tk.NONE)
text_right.pack(fill=tk.BOTH, expand=True)
 
entry_file2 = tk.Entry(frame_right)
entry_file2.pack(fill=tk.X, pady=4)
 
tk.Button(
    frame_right,
    text="Load File",
    command=lambda: select_file(entry_file2, text_right)
).pack(anchor="w")
 
# ---------------- OUTPUT DIFF SECTION ----------------
frame_output = tk.Frame(root, height=250)
frame_output.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
 
tk.Label(frame_output, text="Detailed Diff Output", font=("Arial", 16, "bold")).pack(anchor="w")
 
text_output = scrolledtext.ScrolledText(
    frame_output,
    font=("Consolas", 11),
    wrap=tk.NONE,
    height=10,
    bg="#fafafa"
)
text_output.pack(fill=tk.BOTH, expand=True)
text_output.config(state=tk.DISABLED)
 
# ---- Tag styles for highlighting ----
text_left.tag_config("left_only", background="#ffe6e6")   # light red
text_right.tag_config("right_only", background="#e6f2ff") # light blue
 
root.mainloop()
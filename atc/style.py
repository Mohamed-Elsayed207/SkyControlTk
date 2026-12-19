"""Visual constants and compact Tk controls."""
import tkinter as tk
from tkinter import ttk
from atc.radar import BG, ACCENT, WHITE, MUTED, LABEL, SMALL

PANEL = "#1d2021"
EDGE = "#383e3e"
PICK = "#50422e"
MONO = ("Consolas", -14)
BODY = ("Segoe UI", -12)
HEAD = ("Consolas", -12, "bold")


def theme(root):
    """Style numeric tables and selection separately from warnings."""
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Treeview", background=PANEL, foreground=WHITE,
                    fieldbackground=PANEL, font=("Consolas", -12), rowheight=30,
                    borderwidth=0, relief="flat")
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.configure("Treeview.Heading", background=BG, foreground=MUTED,
                    font=SMALL, relief="flat", borderwidth=0, padding=4)
    style.map("Treeview.Heading", background=[("active", EDGE)])
    style.map("Treeview", background=[("selected", PICK)])
    style.configure("Vertical.TScrollbar", background="#464d4b",
                    arrowcolor=MUTED, bordercolor=BG, troughcolor=BG,
                    darkcolor=EDGE, lightcolor=EDGE)
    style.map("Vertical.TScrollbar", background=[("active", "#646b66")])
    style.configure("TCombobox", arrowcolor=ACCENT, background=PANEL,
                    bordercolor=EDGE, lightcolor=EDGE, darkcolor=EDGE,
                    padding=4)
    style.map("TCombobox", fieldbackground=[("readonly", BG), ("disabled", BG)],
              foreground=[("readonly", WHITE), ("disabled", MUTED)],
              selectbackground=[("readonly", BG)],
              selectforeground=[("readonly", WHITE)])
    root.option_add("*TCombobox*Listbox.background", PANEL)
    root.option_add("*TCombobox*Listbox.foreground", WHITE)


def label(parent, text, color=WHITE, font=MONO):
    return tk.Label(parent, text=text, fg=color, bg=parent["bg"], font=font,
                    anchor="w", padx=0, pady=0, bd=0)


def button(parent, text, command, primary=False):
    return tk.Button(parent, text=text, command=command, cursor="hand2",
                     font=("Segoe UI", -12, "bold"), padx=12, pady=8, bd=0, relief="flat",
                     bg=ACCENT if primary else "#2a2e2e",
                     fg=BG if primary else WHITE, activebackground="#535140",
                     activeforeground=WHITE, disabledforeground="#858d88",
                     highlightthickness=1, highlightbackground=EDGE)


def section(parent, title, note=""):
    bar = tk.Frame(parent, bg=PANEL)
    bar.pack(fill="x", pady=(11, 6))
    label(bar, title, WHITE, HEAD).pack(side="left")
    tag = label(bar, note, MUTED, SMALL)
    tag.pack(side="right")
    tk.Frame(parent, height=1, bg=EDGE).pack(fill="x", pady=(0, 4))
    return tag


def table(parent, columns, widths, rows):
    view = ttk.Treeview(parent, columns=columns, height=rows,
                        show="headings", selectmode="browse")
    for key, width in zip(columns, widths):
        view.column(key, width=width, anchor="w", minwidth=30)
        view.heading(key, text=key.upper(), anchor="w")
    return view

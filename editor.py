"""Scene editor.   python editor.py

Left: scenes.  Middle: the lines in that scene.  Right: the selected line.
"""

import subprocess
import sys
import tkinter as tk
from dataclasses import fields
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

import story
from commands import COMMANDS, If, Jump, Menu

MAIN = Path(__file__).parent / "main.py"


def summary(c):
    if isinstance(c, Menu):
        return "Menu: " + " / ".join(ch["text"] for ch in c.choices)
    values = [str(getattr(c, f.name)) for f in fields(c) if getattr(c, f.name)]
    return f"{type(c).__name__}: {' | '.join(values)}"


class Editor:
    def __init__(self, root):
        self.root = root
        self.story = story.load() if story.STORY_FILE.exists() else {"start": []}
        self.scene = next(iter(self.story))
        self.dirty = False
        root.title("Scene editor")
        root.geometry("1000x600")
        root.protocol("WM_DELETE_WINDOW", self.close)

        top = ttk.Frame(root, padding=6)
        top.pack(fill="x")
        for text, action in (("Save", self.save), ("Play this scene", self.play)):
            ttk.Button(top, text=text, command=action).pack(side="left", padx=2)
        root.bind("<Control-s>", lambda e: self.save())

        body = ttk.Frame(root, padding=6)
        body.pack(fill="both", expand=True)

        self.scene_list = self.column(body, "Scenes", 18, self.pick_scene, (
            ("New", self.new_scene), ("Rename", self.rename_scene),
            ("Delete", self.delete_scene)))
        adders = tuple((f"+ {cls.__name__}", lambda k=key: self.add_line(k))
                       for key, cls in COMMANDS.items())
        self.line_list = self.column(body, "Lines", 42, self.pick_line, adders + (
            ("Up", lambda: self.move(-1)), ("Down", lambda: self.move(1)),
            ("Remove", self.remove_line)))

        self.form = ttk.Frame(body, padding=(10, 0))
        self.form.pack(side="left", fill="both", expand=True)
        self.refresh_scenes()

    def column(self, parent, title, width, on_pick, buttons):
        frame = ttk.Frame(parent)
        frame.pack(side="left", fill="y", padx=4)
        ttk.Label(frame, text=title).pack(anchor="w")
        box = tk.Listbox(frame, width=width, exportselection=False)
        box.pack(fill="y", expand=True)
        box.bind("<<ListboxSelect>>", lambda e: on_pick())
        bar = ttk.Frame(frame)
        bar.pack()
        for i, (text, action) in enumerate(buttons):
            ttk.Button(bar, text=text, command=action, width=8).grid(
                row=i // 3, column=i % 3)
        return box

    # ----- scenes

    def refresh_scenes(self):
        names = list(self.story)
        self.scene_list.delete(0, "end")
        self.scene_list.insert("end", *names)
        self.scene_list.selection_set(names.index(self.scene))
        self.refresh_lines()

    def pick_scene(self):
        if self.scene_list.curselection():
            self.scene = list(self.story)[self.scene_list.curselection()[0]]
            self.refresh_lines()

    def ask_name(self, title, initial=""):
        name = simpledialog.askstring(title, "Scene name:", initialvalue=initial)
        name = (name or "").strip()
        if name in self.story:
            messagebox.showerror(title, f"'{name}' already exists")
            return ""
        return name

    def new_scene(self):
        if name := self.ask_name("New scene"):
            self.story[name] = []
            self.scene, self.dirty = name, True
            self.refresh_scenes()

    def rename_scene(self):
        old = self.scene
        if old == "start":
            messagebox.showinfo("Rename", "The game begins at 'start'.")
        elif new := self.ask_name("Rename", old):
            self.story = {new if k == old else k: v for k, v in self.story.items()}
            for items in self.story.values():  # fix everything pointing here
                for c in items:
                    if isinstance(c, (Jump, If)) and c.goto == old:
                        c.goto = new
                    if isinstance(c, Menu):
                        for ch in c.choices:
                            if ch.get("goto") == old:
                                ch["goto"] = new
            self.scene, self.dirty = new, True
            self.refresh_scenes()

    def delete_scene(self):
        if self.scene != "start" and messagebox.askyesno(
                "Delete", f"Delete '{self.scene}'?"):
            del self.story[self.scene]
            self.scene, self.dirty = next(iter(self.story)), True
            self.refresh_scenes()

    # ----- lines

    def selected(self):
        picked = self.line_list.curselection()
        return picked[0] if picked else None

    def refresh_lines(self, select=None):
        self.line_list.delete(0, "end")
        for c in self.story[self.scene]:
            self.line_list.insert("end", summary(c))
        if select is not None:
            self.line_list.selection_set(select)
            self.line_list.see(select)
        self.pick_line()

    def add_line(self, kind):
        items, at = self.story[self.scene], self.selected()
        at = len(items) if at is None else at + 1
        items.insert(at, COMMANDS[kind]())
        if kind == "menu":
            items[at].choices.append(dict(text="", goto="", when="", do=""))
        self.dirty = True
        self.refresh_lines(at)

    def remove_line(self):
        if (i := self.selected()) is not None:
            del self.story[self.scene][i]
            self.dirty = True
            self.refresh_lines()

    def move(self, step):
        items, i = self.story[self.scene], self.selected()
        if i is not None and 0 <= i + step < len(items):
            items[i], items[i + step] = items[i + step], items[i]
            self.dirty = True
            self.refresh_lines(i + step)

    # ----- the form

    def pick_line(self):
        for widget in self.form.winfo_children():
            widget.destroy()
        i = self.selected()
        if i is None:
            ttk.Label(self.form, text="Add or select a line.").pack(anchor="w")
            return
        item = self.story[self.scene][i]

        def changed():
            self.dirty = True
            self.line_list.delete(i)
            self.line_list.insert(i, summary(item))
            self.line_list.selection_set(i)

        if isinstance(item, Menu):
            self.menu_form(item, i, changed)
            return
        for f in fields(item):
            self.input(self.form, f.name, getattr(item, f.name),
                       lambda v, n=f.name: (setattr(item, n, v), changed()))

    def menu_form(self, menu, index, changed):
        for number, choice in enumerate(menu.choices):
            box = ttk.LabelFrame(self.form, text=f"Choice {number + 1}", padding=4)
            box.pack(fill="x", pady=2)
            for name in ("text", "goto", "when", "do"):
                self.input(box, name, choice.get(name, ""),
                           lambda v, c=choice, n=name: (c.update({n: v}), changed()),
                           small=True)

        def resize(action):
            action()
            self.dirty = True
            self.refresh_lines(index)

        ttk.Button(self.form, text="Add choice", command=lambda: resize(
            lambda: menu.choices.append(dict(text="", goto="", when="", do="")))
        ).pack(side="left")
        ttk.Button(self.form, text="Remove last", command=lambda: resize(
            lambda: menu.choices and menu.choices.pop())).pack(side="left")

    def input(self, parent, name, value, on_change, small=False):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=1)
        ttk.Label(row, text=name, width=6).pack(side="left", anchor="n")
        if name == "text" and not small:
            widget = tk.Text(row, height=8, width=30, wrap="word")
            widget.insert("1.0", value)
            widget.bind("<KeyRelease>",
                        lambda e: on_change(widget.get("1.0", "end-1c")))
        else:
            var = tk.StringVar(value=value)
            if name == "goto":
                widget = ttk.Combobox(row, textvariable=var, values=list(self.story))
            else:
                widget = ttk.Entry(row, textvariable=var)
            var.trace_add("write", lambda *a: on_change(var.get()))
        widget.pack(side="left", fill="x", expand=True)

    # ----- saving and playing

    def save(self):
        missing = story.missing_scenes(self.story)
        if missing and messagebox.askyesno(
                "New scenes", f"Create these scenes?\n{', '.join(missing)}"):
            for name in missing:
                self.story[name] = []
            self.refresh_scenes()
        story.save(self.story)
        self.dirty = False

    def play(self):
        self.save()
        errors = story.problems(self.story)
        if errors:
            messagebox.showerror("Fix these first", "\n".join(errors))
        else:
            subprocess.Popen([sys.executable, str(MAIN), self.scene])

    def close(self):
        if self.dirty:
            answer = messagebox.askyesnocancel("Unsaved changes", "Save first?")
            if answer is None:
                return
            if answer:
                self.save()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    Editor(root)
    root.mainloop()

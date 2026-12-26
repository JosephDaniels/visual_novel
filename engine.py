"""Runs a story. No drawing or input in here."""

import json

import flags
from commands import Menu, Say


class Engine:
    def __init__(self, story, start="start"):
        self.story = story
        self.flags = {}
        self.last_line = None
        self.current = None
        self.jump(start)
        self.step()

    def jump(self, label):
        self.label, self.index = label, 0

    def step(self):
        """Run commands until one waits for the player, or the scene ends."""
        for _ in range(1000):
            items = self.story[self.label]
            if self.index >= len(items):
                self.current = None
                return
            item = items[self.index]
            self.index += 1
            if item.run(self):
                self.current = item
                return
        raise RuntimeError(f"Endless loop near '{self.label}'")

    def advance(self):
        if isinstance(self.current, Say):
            self.step()

    def options(self):
        if isinstance(self.current, Menu):
            return self.current.available(self.flags)
        return []

    def choose(self, number):
        options = self.options()
        if 0 <= number < len(options):
            flags.apply(options[number].get("do", ""), self.flags)
            if options[number].get("goto"):
                self.jump(options[number]["goto"])
            self.step()

    def save(self, path="vn_save.json"):
        if self.current is None:
            return
        data = {"label": self.label, "index": self.index - 1, "flags": self.flags}
        with open(path, "w") as f:
            json.dump(data, f)

    def load(self, path="vn_save.json"):
        try:
            with open(path) as f:
                data = json.load(f)
        except FileNotFoundError:
            return
        if data["label"] not in self.story:
            return  # that scene was renamed or deleted
        self.flags = data["flags"]
        self.label, self.index = data["label"], data["index"]
        before = self.story[self.label][:self.index]
        self.last_line = next((c for c in reversed(before) if isinstance(c, Say)), None)
        self.step()

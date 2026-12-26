"""Reading, writing and checking story.json."""

import json
import os
from dataclasses import asdict
from pathlib import Path

import flags
from commands import COMMANDS, If, Jump, Menu, Do

STORY_FILE = Path(__file__).parent / "story.json"


def load(path=STORY_FILE):
    """Returns {scene name: [command objects]}."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {name: [COMMANDS[item["type"]](**{k: v for k, v in item.items()
                                             if k != "type"})
                   for item in items]
            for name, items in data.items()}


def save(story, path=STORY_FILE):
    data = {name: [{"type": type(c).__name__.lower(), **asdict(c)} for c in items]
            for name, items in story.items()}
    temp = Path(str(path) + ".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(temp, path)  # never leaves a half-written story


def missing_scenes(story):
    wanted = set()
    for items in story.values():
        for c in items:
            if isinstance(c, (Jump, If)):
                wanted.add(c.goto)
            elif isinstance(c, Menu):
                wanted.update(ch.get("goto", "") for ch in c.choices)
    return sorted(wanted - set(story) - {""})


def problems(story):
    """A list of everything wrong, in plain words."""
    found = [f"Scene '{n}' doesn't exist" for n in missing_scenes(story)]
    if "start" not in story:
        found.append("There is no scene called 'start'")
    for name, items in story.items():
        for number, c in enumerate(items, 1):
            where = f"{name}, line {number}"
            try:
                if isinstance(c, If):
                    flags.validate_condition(c.when)
                if isinstance(c, Do):
                    flags.validate_effect(c.do)
                if isinstance(c, Menu):
                    for ch in c.choices:
                        flags.validate_condition(ch.get("when", ""))
                        flags.validate_effect(ch.get("do", ""))
            except ValueError as error:
                found.append(f"{where}: {error}")
            if isinstance(c, (Jump, If)) and not c.goto:
                found.append(f"{where}: needs a scene to go to")
    return found

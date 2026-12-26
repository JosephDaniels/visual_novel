"""What a scene can do. ADD NEW FEATURES HERE.

1. Make a @command @dataclass class. Give every field a default.
2. Write run(engine): return True to wait for the player, False to carry on.

The editor builds a button and a form for it automatically.
A field named "goto" gets a scene dropdown, "text" gets a big box.
"""

from dataclasses import dataclass, field

import flags

COMMANDS = {}


def command(cls):
    COMMANDS[cls.__name__.lower()] = cls
    return cls


@command
@dataclass
class Say:
    who: str = ""     # empty for narration
    text: str = ""

    def run(self, engine):
        engine.last_line = self
        return True


@command
@dataclass
class Menu:
    # each choice: {"text": ..., "goto": ..., "when": ..., "do": ...}
    choices: list = field(default_factory=list)

    def available(self, values):
        return [c for c in self.choices if flags.check(c.get("when", ""), values)]

    def run(self, engine):
        return bool(self.available(engine.flags))


@command
@dataclass
class Jump:
    goto: str = ""

    def run(self, engine):
        engine.jump(self.goto)
        return False


@command
@dataclass
class If:
    when: str = ""
    goto: str = ""

    def run(self, engine):
        if flags.check(self.when, engine.flags):
            engine.jump(self.goto)
        return False


@command
@dataclass
class Do:
    do: str = ""

    def run(self, engine):
        flags.apply(self.do, engine.flags)
        return False

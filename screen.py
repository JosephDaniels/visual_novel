"""Everything about how it looks."""

import pygame

from commands import Say

WIDTH, HEIGHT = 800, 600


def wrap(text, font, width):
    result = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            trial = f"{line} {word}".strip()
            if line and font.size(trial)[0] > width:
                result.append(line)
                line = word
            else:
                line = trial
        result.append(line)
    return result


def draw(screen, font, engine):
    # build the text first, so the box can grow to fit it
    lines = []

    def write(text, color):
        lines.extend((line, color) for line in wrap(text, font, WIDTH - 90))

    current = engine.current
    if isinstance(current, Say):
        if current.who:
            write(current.who, (220, 180, 110))
        write(current.text, (235, 235, 230))
    elif engine.options():
        if engine.last_line:
            write(engine.last_line.text, (235, 235, 230))
        for i, choice in enumerate(engine.options(), 1):
            write(f"{i}. {choice['text']}", (220, 200, 120))
    else:
        write("The end. Press R to restart.", (150, 150, 160))

    screen.fill((30, 32, 40))
    height = max(220, len(lines) * 28 + 40)
    top = HEIGHT - height - 20
    pygame.draw.rect(screen, (15, 15, 20), (20, top, WIDTH - 40, height),
                     border_radius=8)
    for i, (line, color) in enumerate(lines):
        screen.blit(font.render(line, True, color), (45, top + 20 + i * 28))

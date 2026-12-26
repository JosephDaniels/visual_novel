"""Play the story.   python main.py [scene to start from]

Space/click: next   1-9: choose   F5/F9: save/load   R: restart and reload
"""

import sys

import pygame

import story
from engine import Engine
from screen import HEIGHT, WIDTH, draw


def main():
    start = sys.argv[1] if len(sys.argv) > 1 else "start"
    loaded = story.load()
    errors = story.problems(loaded)
    if errors:
        sys.exit("\n".join(errors))

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Visual novel")
    font = pygame.font.Font(None, 30)
    clock = pygame.time.Clock()
    engine = Engine(loaded, start)
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                engine.advance()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    engine.advance()
                elif pygame.K_1 <= event.key <= pygame.K_9:
                    engine.choose(event.key - pygame.K_1)
                elif event.key == pygame.K_r:
                    fresh = story.load()
                    errors = story.problems(fresh)
                    if errors or start not in fresh:
                        print("\n".join(errors or [f"No scene '{start}'"]))
                    else:
                        engine = Engine(fresh, start)
                elif event.key == pygame.K_F5:
                    engine.save()
                elif event.key == pygame.K_F9:
                    engine.load()
        draw(screen, font, engine)
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()

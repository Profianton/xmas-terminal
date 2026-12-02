import asyncio
import random
from collections.abc import Callable

ESC = "\033["


def color(n) -> str:
    return f"{ESC}38;5;{n}m"


RESET = f"{ESC}39m"
BLACK_BACKGROUND = f"{ESC}48;2;0;0;0m"

COLOR_TREE = color(2)
COLOR_STAR = color(227)
COLOR3 = color(120)
COLOR5 = color(223)

COLOR_LIGHTS = [
    color(111),
    color(208),
    color(198),
    color(155),
]

MOON_COLOR = color(228)

SNOWFLAKE_COLORS = [
    RESET,
    color(238),
    color(99),
    color(241),
    color(96),
]

TREE = [
    "          *",
    "         / \\",
    "        / 0 \\",
    "       / 1   \\",
    "      /       \\",
    "     /_ 2  1  _\\",
    "      /       \\",
    "     /  1   2  \\",
    "    /           \\",
    "   /   0  3  0   \\",
    "  /_        1    _\\",
    "   /    2        \\",
    "  /  1   0   0    \\",
    " /    3         3  \\",
    "/  2        1       \\",
    "---------------------",
    "         |||",
    "        /|||\\",
]

TREE_HEIGHT = 18
TREE_WIDTH = 21

SIGN = [
    "  ┌────────────────────────┐",
    f"  │{COLOR5} Merry Christmas!      {color(130)} │",
    f"  │{COLOR5} From Anton!           {color(130)} │",
    f"  │{COLOR5} Based on xmas.ysap.sh!{color(130)} │",
    "  └────────────────────────┘",
    "          │ │",
    "          │ │",
    "         /└─┘\\",
]

SIGN_HEIGHT = 8

MOON = [
    "  _.._",
    " .' .-'`",
    "/  /",
    "|  |",
    "\\  '.___.;",
    " '._  _.'",
    "    ``",
]


def move_cursor(y: int, x: int) -> str:
    return f"{ESC}{y + 1};{x + 1}H"


CLEAR_SCREEN = f"{ESC}2J{ESC}H"


def draw_lines(lines: list[str], x: int, y: int, prefix: str = ""):
    out: str = ""

    for line in lines:
        out += move_cursor(y, x)
        out += prefix + line + RESET
        y += 1

    return out


def colorize_tree(lightidx: int):
    result = []

    for line in TREE:
        line = line.replace("*", f"{color(227)}*{COLOR_TREE}")

        for digit in range(4):
            light_color = COLOR_LIGHTS[(lightidx + digit) % len(COLOR_LIGHTS)]

            line = line.replace(f" {digit} ", f" {light_color}o{COLOR_TREE} ")

        result.append(COLOR_TREE + line + RESET)

    return result


async def main(
    get_size: Callable[[], tuple[int, int]],
    snowflake_chars: str = "*.",
    spf: float = 0.05,
):

    snowflakes = []
    lightidx = 0
    frames = 0

    yield (f"{ESC}?1049h{ESC}?25l{BLACK_BACKGROUND}{CLEAR_SCREEN}").encode()

    try:
        while True:
            columns, rows = get_size()

            out = BLACK_BACKGROUND + CLEAR_SCREEN

            # Draw Christmas tree
            tree = colorize_tree(lightidx)

            out += draw_lines(tree, 2, max(0, rows - TREE_HEIGHT - 1))

            # Draw greeting sign
            sign_x = min(columns - 22, 28)

            out += draw_lines(
                SIGN, max(0, sign_x), max(0, rows - SIGN_HEIGHT - 1), color(130)
            )

            # Draw moon
            out += draw_lines(MOON, max(0, columns - 20), 3, MOON_COLOR)

            # Update snowflakes
            updated_snowflakes = []

            for x, y, col, char in snowflakes:
                y += 1

                if y < rows and x < columns:
                    updated_snowflakes.append((x, y, col, char))

            snowflakes = updated_snowflakes

            # Add new snowflake
            snowflakes.append(
                (
                    random.randrange(max(1, columns)),
                    0,
                    random.choice(SNOWFLAKE_COLORS),
                    random.choice(snowflake_chars),
                )
            )

            # Draw snowflakes LAST so they appear over the tree
            for x, y, col, char in snowflakes:
                if 0 <= x < columns and 0 <= y < rows:
                    out += move_cursor(y, x)
                    out += f"{col}{char}{RESET}"

            # Animate lights
            frames += 1

            if frames >= 10:
                frames = 0
                lightidx += 1

            yield out.encode()

            await asyncio.sleep(spf)

    finally:
        yield (f"{RESET}{ESC}?25h{ESC}?1049l").encode()


# if __name__ == "__main__":
#     import shutil
#     async def run():
#         async for frame in main(lambda: shutil.get_terminal_size(fallback=(80, 24))):
#             import sys

#             sys.stdout.buffer.write(frame)
#             sys.stdout.buffer.flush()

#     try:
#         asyncio.run(run())
#     except KeyboardInterrupt:
#         pass

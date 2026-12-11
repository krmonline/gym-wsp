"""Ways to write the 8 rounded game numbers in the prompt. lunarlander_wsp.prompt is "plain"."""

NAMES = ["x", "y", "vx", "vy", "angle", "spin", "left", "right"]


def plain(q):
    return " ".join(str(v) for v in q) + ":"


def signed(q):
    """Fixed width, sign always shown: every number is 3 tokens, so position says which value it is."""
    return " ".join(f"{max(-99, min(99, v)):+03d}" for v in q[:6]) + f" {q[6]} {q[7]}:"


def named(q):
    return " ".join(f"{n}={v}" for n, v in zip(NAMES, q)) + ":"


def named_signed(q):
    return " ".join(f"{n}={max(-99, min(99, v)):+03d}" for n, v in zip(NAMES[:6], q[:6])) + f" left={q[6]} right={q[7]}:"


def lines(q):
    return "\n".join(f"{n}: {v}" for n, v in zip(NAMES, q)) + "\naction:"


def words(q):
    """Signs as words (minus/plus), magnitude as a number."""
    w = lambda v: ("minus " if v < 0 else "plus " if v > 0 else "") + str(abs(v))  # noqa: E731
    return ", ".join(f"{n} {w(v)}" for n, v in zip(NAMES, q)) + ". action:"


FORMATS = {f.__name__: f for f in [plain, signed, named, named_signed, lines, words]}

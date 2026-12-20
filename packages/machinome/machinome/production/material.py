"""Production's check of a positive number.

`Material` is defined in `machinome.material`, where a part's material
lives; reading it from this module still works, gives the same class, and
warns once at each line that reads it.
"""

import math
import sys
import warnings


def positive(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{name} must be finite and positive")


#: The lines that read `Material` here, each warned once: `(file, line)`.
_warned = set()

#: The names this module no longer defines and still answers.
_MOVED = frozenset(("Material",))


def __getattr__(name):
    if name not in _MOVED:
        raise AttributeError(
            f"module {__name__!r} has no attribute {name!r}"
        )
    # `from ... import Material` reads the name from the importing frame,
    # so the frame above this one is the line that reads it.
    frame = sys._getframe(1)
    place = (frame.f_code.co_filename, frame.f_lineno)
    if place not in _warned:
        _warned.add(place)
        warnings.warn(
            "machinome.production.material is deprecated and will be "
            "removed; import Material from machinome.material",
            FutureWarning,
            stacklevel=2,
        )
    from machinome.material import Material

    return Material

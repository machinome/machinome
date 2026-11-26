# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+
"""A model's own app: a React application the viewer shows in place of its
panel, kept in the project's source beside the model.

A node class declares it in its body, under any attribute name::

    from machinome.app import App

    class Calculator(AssemblyNode):
        app = App('app/index.tsx')

The path names a TypeScript or JavaScript file relative to the file of the
class whose body declares it. Its form is checked where the ``App`` is
made; whether the file exists is judged where the model is published. A
node has one app, and only the published root's is read.

This module imports nothing of machinome, as ``machinome/layers.py``
imports nothing: it is on the import path of every project module that
declares an app and of ``machinome/node/declarative.py``, which recognises
an app by ``isinstance``.
"""
import inspect
import os
from dataclasses import dataclass, field

#: The files a model's app may be: its entry is a TypeScript or JavaScript
#: module.
APP_SUFFIXES = ('.tsx', '.ts', '.jsx', '.js')


@dataclass(frozen=True, eq=False)
class App:
    """A model's app, ``App(path)``.

    ``path`` is a non-empty relative POSIX path to a ``.tsx``, ``.ts``,
    ``.jsx`` or ``.js`` file, relative to the file of the class whose body
    declares the ``App``; any other value is refused where it is made. An
    app never changes once made, and it is equal only to itself: two
    ``App`` objects are two declarations. ``owner`` and ``attribute`` are
    the class and the name whose body declared it, None until then.
    """

    path: str
    owner: type = field(default=None, init=False)
    attribute: str = field(default=None, init=False)

    def __post_init__(self):
        value = self.path
        if (isinstance(value, str) and value and not value.startswith('/')
                and '\\' not in value
                and not (len(value) > 1 and value[1] == ':')
                and value.endswith(APP_SUFFIXES)):
            return
        raise TypeError(
            f"App({value!r}) names no app: an App names a TypeScript or "
            f"JavaScript file, ending in .tsx, .ts, .jsx or .js, by a path "
            f"relative to the file of the class that declares it, such as "
            f"App('app/index.tsx')")

    def __set_name__(self, owner, attribute):
        # The first placement is the declaration; a later one is judged by
        # the node class that sees it. Nothing is raised here: Python 3.11
        # wraps an exception raised in __set_name__ in a RuntimeError.
        if self.owner is None:
            object.__setattr__(self, 'owner', owner)
            object.__setattr__(self, 'attribute', attribute)

    @property
    def entry(self):
        """The absolute path of the app's entry file, relative to the file
        of the class that declared it."""
        if self.owner is None:
            raise RuntimeError(f'{self!r} is declared in no class body, so '
                               f'its path is relative to no file')
        directory = os.path.dirname(
            os.path.realpath(inspect.getfile(self.owner)))
        return os.path.normpath(os.path.join(directory, self.path))

    def declared_on(self, klass):
        """The declaration as written, quoted under `klass`:
        ``Enigma.app = App('app/index.tsx')``."""
        return f'{klass.__name__}.{self.attribute} = {self!r}'

    def __repr__(self):
        return f'App({self.path!r})'

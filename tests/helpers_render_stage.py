# author: Stephen Eaton
"""The #637 tier-3 shared scaffold stage: one Copier render per key.

Suite-cost work (issue madeinoz67/BenchWeave#637, ADR
``docs/adr/0637-tier-3-suite-cost-staging.md``) targets test families that
render the SAME scaffold key once per test, where the rendered bytes are a
pure function of the key plus the SDK's committed template bytes. Such a
family renders the key ONCE into an immutable module-scoped stage and hands
every test a writable ``shutil.copytree`` copy.

What stays real
---------------
* The stage is built with the real ``benchweave_sdk.scaffold.create_project``
  — its Copier run, descriptor validation, LF enforcement, answer-file
  generation and git work all run on that one render.
* A key used only once gets no stage: one render plus one copy saves
  nothing, so single-use keys stay on the fresh-render path.
* A test that mutates its own project mutates only its own copy; the stage
  is never written after construction, so no test can reach another test's
  tree or the stage itself.

Byte identity is a precondition, not an assumption
--------------------------------------------------
Sharing is allowed only after two fresh renders of the key compare
identical over the complete tree (content, modes, symlinks). The probe that
proves it for an adopting family is recorded in that family's commit; this
module never trades correctness for speed quietly.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from benchweave_sdk.scaffold import create_project


class RenderStage:
    """An immutable rendered-scaffold stage, one tree per render key.

    ``open`` binds the stage to a scratch root (a module-scoped
    ``tmp_path_factory`` directory, so each xdist worker has its own stage);
    ``tree`` renders a key once with the real ``create_project``; ``copy_to``
    gives a test a writable copy of that render.
    """

    def __init__(self) -> None:
        self._root: Path | None = None
        self._trees: dict[tuple[str, bool, bool], Path] = {}

    def open(self, root: Path) -> None:
        self._root = root

    def close(self) -> None:
        self._root = None
        self._trees.clear()

    def tree(
        self,
        package: str,
        *,
        with_ui: bool = False,
        provider_transport: bool = False,
    ) -> Path:
        """The one real render for this key, built on first use."""
        if self._root is None:
            raise RuntimeError("render_stage: open() the stage before use")
        key = (package, with_ui, provider_transport)
        stage = self._trees.get(key)
        if stage is None:
            stage = self._root / f"{package}-ui{int(with_ui)}-pt{int(provider_transport)}"
            create_project(
                stage,
                package,
                with_ui=with_ui,
                provider_transport=provider_transport,
            )
            self._trees[key] = stage
        return stage

    def copy_to(
        self,
        destination: Path,
        package: str,
        *,
        with_ui: bool = False,
        provider_transport: bool = False,
    ) -> Path:
        """Copy the staged render of this key to ``destination``."""
        shutil.copytree(
            self.tree(package, with_ui=with_ui, provider_transport=provider_transport),
            destination,
        )
        return destination

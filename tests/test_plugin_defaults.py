# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

from docling.models.plugins.defaults import table_structure_engines
from docling.models.stages.table_structure.table_structure_model import (
    TableStructureModel,
)


def test_table_structure_engines_does_not_require_torch():
    # Engines that need PyTorch must not make the whole registry unimportable
    # in a torch-free deployment. See #6029.
    engines = table_structure_engines()["table_structure_engines"]
    assert TableStructureModel in engines

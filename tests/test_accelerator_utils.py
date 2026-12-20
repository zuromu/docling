# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

from docling.datamodel.accelerator_options import AcceleratorDevice
from docling.utils.accelerator_utils import decide_device


def test_decide_device_cpu_does_not_require_torch():
    # A CPU-only deployment does not install PyTorch, so deciding on CPU must
    # not import it. See #6029.
    assert decide_device(AcceleratorDevice.CPU.value) == "cpu"

from ecologits.status_messages import (
    ModalityAudioEditingUnvalidatedWarning,
    ModalityEditingUnvalidatedWarning,
)
from ecologits.status_messages import WarningMessage
from ecologits.tracers.utils import _EDITING_TASKS


def test_editing_tasks_membership():
    assert _EDITING_TASKS == {"img2img", "inpaint", "vid2vid"}


def test_image_editing_warning_is_registered():
    warning = WarningMessage.from_code("modality-editing-unvalidated")

    assert isinstance(warning, ModalityEditingUnvalidatedWarning)
    assert warning.code == "modality-editing-unvalidated"


def test_audio_editing_warning_code():
    warning = ModalityAudioEditingUnvalidatedWarning()

    assert warning.code == "modality-audio-editing-unvalidated"

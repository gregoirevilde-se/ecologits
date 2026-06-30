import pytest

from ecologits.tracers.utils import audio_impacts
from ecologits.utils.range_value import RangeValue

_STABLE_AUDIO_PARAMS = dict(
    provider="stabilityai",
    model_name="stable-audio-open",
    task="txt2audio",
    n_steps=100,
    guidance_scale=7.0,
    duration_s=10.0,
)


def _energy_mean(value):
    if isinstance(value, RangeValue):
        return (value.min + value.max) / 2
    return value


def test_audio_impacts_txt2audio_returns_range_value():
    result = audio_impacts(**_STABLE_AUDIO_PARAMS)

    assert result.energy is not None
    assert isinstance(result.energy.value, RangeValue)


def test_audio_impacts_txt2audio_energy_positive():
    result = audio_impacts(**_STABLE_AUDIO_PARAMS)

    energy = result.energy.value
    energy_min = energy.min if isinstance(energy, RangeValue) else energy
    assert energy_min > 0


def test_audio_impacts_energy_scales_linearly_with_steps():
    result_100 = audio_impacts(
        provider="stabilityai",
        model_name="stable-audio-open",
        task="txt2audio",
        n_steps=100,
        guidance_scale=7.0,
        duration_s=10.0,
    )
    result_200 = audio_impacts(
        provider="stabilityai",
        model_name="stable-audio-open",
        task="txt2audio",
        n_steps=200,
        guidance_scale=7.0,
        duration_s=10.0,
    )

    mean_100 = _energy_mean(result_100.energy.value)
    mean_200 = _energy_mean(result_200.energy.value)
    ratio = mean_200 / mean_100
    assert ratio == pytest.approx(2.0, rel=0.05)


def test_audio_impacts_energy_scales_with_duration():
    result_10s = audio_impacts(
        provider="stabilityai",
        model_name="stable-audio-open",
        task="txt2audio",
        n_steps=100,
        guidance_scale=7.0,
        duration_s=10.0,
    )
    result_20s = audio_impacts(
        provider="stabilityai",
        model_name="stable-audio-open",
        task="txt2audio",
        n_steps=100,
        guidance_scale=7.0,
        duration_s=20.0,
    )

    mean_10s = _energy_mean(result_10s.energy.value)
    mean_20s = _energy_mean(result_20s.energy.value)
    assert mean_20s > mean_10s


def test_audio_impacts_tango_txt2audio_energy_positive():
    result = audio_impacts(
        provider="declare-lab",
        model_name="tango-full",
        task="txt2audio",
        n_steps=100,
        guidance_scale=3.0,
        duration_s=10.0,
    )

    assert result.energy is not None
    energy = result.energy.value
    energy_min = energy.min if isinstance(energy, RangeValue) else energy
    assert energy_min > 0

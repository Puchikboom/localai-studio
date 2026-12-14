"""Unit tests for VRAM/RAM profiles and the VRAM estimator."""

from __future__ import annotations

from app.profiles import PROFILES, estimate_model_vram_mb, profile_for_vram


def test_no_gpu_is_cpu_profile():
    assert profile_for_vram(None).key == "cpu"
    assert profile_for_vram(0).key == "cpu"


def test_boundaries_map_to_expected_profiles():
    assert profile_for_vram(4096).key == "vram-4"
    assert profile_for_vram(8192).key == "vram-8"
    assert profile_for_vram(12288).key == "vram-12"
    assert profile_for_vram(16384).key == "vram-16"
    assert profile_for_vram(24576).key == "vram-24"


def test_profiles_are_ordered_and_cover_all_ranges():
    # Every VRAM value from 1 to 48 GB maps to a profile.
    for gb in range(1, 49):
        assert profile_for_vram(gb * 1024) is not None
    # Bounds are strictly increasing.
    mins = [p.vram_min_mb for p in PROFILES]
    assert mins == sorted(mins)


def test_max_params_grows_with_vram():
    small = profile_for_vram(4096).max_params_b
    large = profile_for_vram(24576).max_params_b
    assert large > small


def test_vram_estimate_includes_kv_overhead():
    size = 3 * 1024 * 1024 * 1024  # 3 GB file
    base = estimate_model_vram_mb(size, 4096)
    bigger = estimate_model_vram_mb(size, 16384)
    assert base > 3072
    assert bigger > base

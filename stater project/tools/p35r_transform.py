"""Versioned scene rotation fix following the frozen P35I native failure.

Scene rotationMatrix contains three native column vectors, NOT row-major
matrix coefficients. Forest JSON has a separate, still-unverified contract.
This module does not build, stage, launch, or mutate any accepted artifact.
"""
import math

import numpy as np

from p32_placement import validate
from p35_world import spatial_record as frozen_spatial_record


def decode_scene_basis(serialized):
    """Return a mathematical local-to-world basis; retain authored precision."""
    values = np.asarray(serialized, dtype=float)
    if values.shape != (9,) or not np.isfinite(values).all():
        raise ValueError('Scene rotation requires exactly nine finite numbers')
    return values.reshape(3, 3).T.copy()


def encode_scene_basis(basis):
    values = np.asarray(basis, dtype=float)
    if values.shape != (3, 3) or not np.isfinite(values).all():
        raise ValueError('Scene basis requires a finite 3 by 3 matrix')
    return values.T.ravel().tolist()


def scene_rotation(source_serialized, placement):
    """Compose one rigid yaw with the source's native basis, preserving scale.

    For source serialized chunks S and mathematical yaw R, output S @ R.T.
    Do not transpose the old R @ S output: it corrupts asymmetric source bases.
    No normalization, orthogonalization, pitch, roll, or geometry edits.
    """
    validate(placement)
    source = decode_scene_basis(source_serialized)
    angle = math.radians(placement['yaw_degrees'])
    c, s = math.cos(angle), math.sin(angle)
    yaw = np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])
    return encode_scene_basis(yaw @ source)


def spatial_record(canonical, source, placement, evidence):
    """Successor adapter, retaining the frozen dispatcher/default policies.

    Only the serialized orientation differs from the consumed compiler.
    Missing rotations still require its class-specific native default witness.
    """
    out, used = frozen_spatial_record(canonical, source, placement, evidence)
    if 'rotationMatrix' in out:
        source_rotation = source.get('rotationMatrix')
        if source_rotation is None:
            source_rotation = evidence.get(source['class'], {}).get('rotationMatrix')
        if source_rotation is None:
            raise ValueError('Source/default scene rotation not established')
        out['rotationMatrix'] = scene_rotation(source_rotation, placement)
    return out, used

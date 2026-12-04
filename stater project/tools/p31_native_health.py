"""Bounded native failure classification, without launching or altering evidence."""
import re


def scene_failures(text):
    failures = []
    for line in text.splitlines():
        if re.search(r'Shape with invalid detail levels:', line, re.I):
            failures.append({'kind': 'invalid_shape_detail_levels', 'line': line})
        elif re.search(r'Unable to deserialize file .*items\.level\.json|NoMesh|unable to load shape|failed.*(?:COLLADA|XML)', line, re.I):
            failures.append({'kind': 'native_scene_or_import_failure', 'line': line})
    return failures


def acceptance(text, human_crossing):
    """Markers and exit0 cannot override native errors or an unsuccessful drive."""
    failures = scene_failures(text)
    return {'scene_failures': failures,
            'continuous_crossing': 'Failed' if human_crossing is False else 'Unknown',
            'accepted': False if failures or human_crossing is False else None}

"""Reuse installed dependency evidence and verify Akagi's extra ambience."""
import hashlib
import zipfile
import p24_base_game as prior


def inspect(source):
    result=prior.inspect(source_archive=source)
    extra='Amb_WC_Forest'
    requests=[b for b in result['report']['blockers'] if b.get('reference')==extra]
    if requests:
        archive=prior.INSTALLED/'gameengine.zip'
        with zipfile.ZipFile(archive) as z:data=z.read(prior.MANAGED)
        definition=prior._definition(data,extra,'SFXAmbience')
        proof={'archive':str(archive),'member':prior.MANAGED,
               'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
        result['reference_names'][extra]=extra
        result['report']['evidence'].append(proof)
        result['report']['blockers']=[b for b in result['report']['blockers'] if b not in requests]
        for b in requests:
            result['report']['edges'].append({**b,'resolution':'verified-installed-definition',
                'native_identity':extra,'definition':definition,'evidence':proof,
                'opaque_FMOD_playback':'Unknown; installed declaration only'})
    return result

# Independent QA — first P2.2 native fixture failure

Client date2026-11-08, Europe/Paris. Read-only review only. No generator, pinned build, source archive, installation or completed runtime profile was changed. No staging, launch, retry, cache deletion or native parser API invocation occurred. Only this report and `serialization_analysis.local.json` were written.

## Observed outcome

**The fixture failed runtime acceptance despite normal process exit0.** At26.784–26.790s, both generated DAE paths repeatedly report `Failed to load XML document from memory`, then `Could not parse`, failed TSShape creation and TSStatic shape-loading errors. There are4document-load failures, one per attempted source/visibility instance, across2unique DAE files. At32.91089–32.91104s all4consumer records expose target/material **NoMesh**, defined by `/core/art/shapes/main.materials.json`. This is actual native fallback evidence, not merely insufficient material-inspection evidence.

The2independently registered canonical Material definitions retain the expected texture fields:4Akina channels including opacity;3Akagi channels with empty opacity; all7compiled DDS references available. Those definitions cannot establish intended bindings because the intended geometry never loaded. Effective per-consumer material isolation remains **Unknown**; mesh import/load is **Failed**. No claim about source geometry's engine conversion, proper source pixels or physical behavior is supported by this session.

Both source archives still match their established SHA256 pins. The staged ZIP equals the reviewed build package SHA256`7e3f996d550e11464442b6435253f247f9cdf61068ea0eb55ae15222bed02964`. Each staged DAE member equals the build ZIP member and generated loose-tree bytes. Thus accidental staging corruption or a different fixture revision is not supported by this review. Authorization flags Bootstrap/Prototype are bothfalse; no further start is authorized.

## Verified by static comparison — serialization differences

Both original DAEs begin without BOM:

```xml
<?xml version="1.0" encoding="utf-8"?>
<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
```

Both generated DAEs also have no BOM, but begin:

```xml
<?xml version='1.0' encoding='utf-8'?>
<ns0:COLLADA xmlns:ns0="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
```

Each original file is124354bytes; each derivative125380bytes. Each has90XML elements and135LF line breaks with noCRLF. Generated XML has154opening/closing `ns0:` tag occurrences, where source has0. Empty `library_images` spelling changes from `<library_images/>` to `<ns0:library_images />`. The unused xsi namespace declaration disappears, the XML declaration uses single quotes, and element namespace spelling changes globally. Both parse to the same expanded root `{http://www.collada.org/2005/11/COLLADASchema}COLLADA` in ElementTree. Previous complete-tree static comparisons correctly proved identity-only changes in the expanded XML representation; they did **not** prove that this lexical serialization was accepted by BeamNG's native COLLADA importer.

Source/derived DAE hashes:

| Pilot | Source SHA256 | Generated SHA256 |
|---|---|---|
| Akina | fdad7aa0945b1f4d1faa442a1b185baa03dbb66178746b565dcff1b2c07216cc | 321924b3dd72833c33d97c33fbe2254733ee7b368cbafabb12c39be8d5186d06 |
| Akagi | 9f18fd23e13dcff00258ad47c60bf81192802b554c68d78b4d1c2dc494037ce9 | bae3933c1c701db7a9a26d8031bfcc0be2510997929c838cea57a71c57945ad1 |

All canonical material names have78characters. The generated paths and identifiers are ordinary ASCII and valid to the reviewed Python XML parser. Native length limits or schema interpretation were not established.

Read-only installed-content comparison found `core/art/shapes/spawn_arrow.DAE` in gameengine.zip already uses a single-quoted XML declaration, a default COLLADA namespace and no xsi declaration. Camera/no_mesh DAEs use double quotes, the default namespace and xsi. All3also ship CDAE members, so these source examples are convention evidence rather than proof of a fresh native parse during this session. Their exact bytes/hashes are recorded in the analysis JSON.

## Evidence-ranked hypotheses

| Rank | Hypothesis | Supporting evidence | Limit / contrary evidence |
|---:|---|---|---|
|1 | Native COLLADA loader rejects or mishandles prefixed `ns0:COLLADA` / prefixed child names | The major systematic serializer change affects every element; both similarly serialized derivatives fail immediately at XML-document loading; source/installed conventions use an unprefixed root with default namespace | No native parser implementation, detailed native XML diagnostic or isolated prefix-only comparison has been observed. **Leading hypothesis, not established root cause.** |
|2 | Another XML lexical normalization is incompatible, alone or combined | Declaration quote style, removed unused xsi namespace and empty-element spacing also changed during serialization | They are accepted by the static parser; installed spawn_arrow source already has single quotes and noxsi. No evidence that BOM/encoding is responsible: bothfiles are UTF8 without BOM and preserve line counts. Lower likelihood than prefix handling. |
|3 | New material/effect ID length or native identity/schema handling blocks document loading | Material/effect IDs were deliberately renamed; generated material names are78characters | Both names register as global Material objects successfully, and static XML local references resolve. The native error is generic, so DAE-specific identifier behavior is not ruled out; no observed native length limit justifies asserting it. |
|4 | Relocation, package reading or a native cache/resource interaction | Shapes moved to canonical paths and depend on fresh native import instead of old cache context | Staged ZIP/member bytes exactly match reviewed build; native errors identify the intended paths; both globals/textures resolve. No corrupt package or stale cache evidence was found. Do not delete caches or modify profiles on this hypothesis. |
|5 | Geometry data corruption, texture deduplication or material merge caused the failure | These are integration concerns generally | No numerical/topological mutation was found by the prior full-tree preservation checks, while current failure occurs before intended meshes exist. Texture/global Material availability is observed. No evidence supports blaming DDS sharing or the earlier shared-material hybrid for this XML-document failure. |

No evidence points to Windows permissions, Steam integration, graphics API selection, the previous editor crash or startup userpath failure as the cause of this bounded import failure. They should not be reinvestigated without new evidence.

## Proposed smallest next question; no implementation or authorization

The next useful investigation is whether retaining the observed source-style **default namespace / unprefixed COLLADA element serialization** changes native parse acceptance while holding the canonical identities, material/texture fields, geometry, transforms and package layout constant. First prepare/review that serialization-only candidate and prove the same protected expanded-tree content; then request a separate explicit native test scope. Do not silently shorten identifiers, add fallback definitions, change texture paths, alter renderer, clear caches or change materials in the same attempt. If the default-namespace candidate still fails, the failure would justify examining the next ranked lexical/identity variable. This report does not create that candidate and authorizes no start.

A successful future mesh parse would still leave actual independent material binding to verify. Constantwhite Akina opacity means natural pixels or opacity debug alone cannot prove the exact distinction. The existing source-equivalent acceptance criteria and later separate diagnostic gate remain necessary. No full-stage import, connector, terrain or12stage compatibility conclusion follows from either static preservation or this failed prop fixture.

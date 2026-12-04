"""P2.4 source-preserving actual Akina COLLADA identity conversion.

Only the observed Akina static-mesh COLLADA 1.4.1 dialect is accepted. Material
names/IDs, corresponding effect IDs, primitive symbols and their exact local
references may change. Numerical payloads, hierarchy, names of geometry/LOD
nodes and every other XML value must survive exactly. Triangles, unmaterialed
lines and polylist structures remain unchanged, with strict reference/count
validation. Observed embedded image chains are declared dependencies. An
optional explicit URI map authorizes exact image/init_from text-span edits;
all other chain values remain unchanged. Callers must resolve/package these
dependencies or explicitly dispose the DAE as provenance-only. Controllers,
animation, extras and unfamiliar XML fail
closed. A caller must register source-equivalent canonical runtime materials;
the embedded Lambert defaults are not the BeamNG material definitions.

Conversion edits exact attribute-value byte spans in the source document.
Declaration, namespaces, quoting, whitespace, numeric text and all bytes
outside those approved spans remain identical. An independent parsed-tree
comparison still enforces the original structural/numerical contract.
Source bytes are inputs only. No file, ZIP, game or runtime-profile writes.
"""
import hashlib
import math
import re
import xml.etree.ElementTree as ET
from xml.parsers import expat


NS = 'http://www.collada.org/2005/11/COLLADASchema'
Q = '{' + NS + '}'
VERSION = 'p24-dae-identity-1-source-spans'
MAX_BYTES = 32 * 1024 * 1024
NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_.-]*\Z')

# Parent grammar, not merely a flat tag allowlist. No image/effect sampler
# paths can slip through as unknown-but-unchanged runtime dependencies.
CHILDREN = {
    'COLLADA': {'asset', 'library_effects', 'library_images', 'library_materials',
                'library_geometries', 'library_visual_scenes', 'scene'},
    'asset': {'contributor', 'created', 'modified', 'unit', 'up_axis'},
    'contributor': {'author', 'authoring_tool'},
    'library_effects': {'effect'}, 'effect': {'profile_COMMON'},
    'profile_COMMON': {'newparam', 'technique'},
    'newparam': {'surface', 'sampler2D'}, 'surface': {'init_from'},
    'sampler2D': {'source'}, 'image': {'init_from'}, 'technique': {'lambert'},
    'lambert': {'emission', 'diffuse', 'reflectivity', 'index_of_refraction'},
    'emission': {'color'}, 'diffuse': {'color', 'texture'},
    'reflectivity': {'float'}, 'index_of_refraction': {'float'},
    'library_images': {'image'},
    'library_materials': {'material'}, 'material': {'instance_effect'},
    'library_geometries': {'geometry'}, 'geometry': {'mesh'},
    'mesh': {'source', 'vertices', 'triangles', 'lines', 'polylist'},
    'source': {'float_array', 'technique_common'},
    'technique_common': {'accessor', 'instance_material'},
    'accessor': {'param'}, 'vertices': {'input'},
    'triangles': {'input', 'p'}, 'lines': {'input', 'p'},
    'polylist': {'input', 'vcount', 'p'},
    'library_visual_scenes': {'visual_scene'}, 'visual_scene': {'node'},
    'node': {'matrix', 'node', 'instance_geometry'},
    'instance_geometry': {'bind_material'}, 'bind_material': {'technique_common'},
    'instance_material': {'bind_vertex_input'},
    'scene': {'instance_visual_scene'},
}
ATTRS = {
    'COLLADA': {'version'}, 'unit': {'name', 'meter'},
    'effect': {'id'}, 'newparam': {'sid'}, 'surface': {'type'},
    'image': {'id', 'name'}, 'texture': {'texture', 'texcoord'}, 'technique': {'sid'}, 'color': {'sid'}, 'float': {'sid'},
    'material': {'id', 'name'}, 'instance_effect': {'url'},
    'geometry': {'id', 'name'}, 'source': {'id', 'name'},
    'float_array': {'id', 'count'}, 'accessor': {'source', 'count', 'stride'},
    'param': {'name', 'type'}, 'vertices': {'id'},
    'input': {'semantic', 'source', 'offset', 'set'},
    'triangles': {'count', 'material'}, 'lines': {'count'},
    'polylist': {'count', 'material'},
    'visual_scene': {'id', 'name'}, 'node': {'id', 'name', 'type'},
    'matrix': {'sid'}, 'instance_geometry': {'url', 'name'},
    'instance_material': {'symbol', 'target'},
    'bind_vertex_input': {'semantic', 'input_semantic', 'input_set'},
    'instance_visual_scene': {'url'},
}
LEAVES = {'author', 'authoring_tool', 'created', 'modified', 'up_axis', 'unit',
          'color', 'float', 'instance_effect', 'float_array', 'param', 'input',
          'p', 'vcount', 'init_from', 'texture', 'matrix', 'bind_vertex_input', 'instance_visual_scene'}
TEXT_LEAVES = {'author', 'authoring_tool', 'created', 'modified', 'up_axis',
               'color', 'float', 'float_array', 'p', 'vcount', 'init_from', 'source', 'matrix'}
REQUIRED_ATTRS = {
    'unit': {'name', 'meter'}, 'effect': {'id'},
    'newparam': {'sid'}, 'surface': {'type'}, 'image': {'id', 'name'},
    'texture': {'texture', 'texcoord'},
    'material': {'id', 'name'}, 'instance_effect': {'url'},
    'geometry': {'id'}, 'source': {'id'}, 'float_array': {'id', 'count'},
    'accessor': {'source', 'count', 'stride'}, 'param': {'name', 'type'},
    'vertices': {'id'}, 'input': {'semantic', 'source'},
    'triangles': {'count', 'material'}, 'lines': {'count'},
    'polylist': {'count', 'material'}, 'visual_scene': {'id'},
    'node': {'id', 'name', 'type'}, 'matrix': {'sid'},
    'instance_geometry': {'url'}, 'instance_material': {'symbol', 'target'},
    'bind_vertex_input': {'semantic', 'input_semantic', 'input_set'},
    'instance_visual_scene': {'url'},
}


def _tag(element):
    if not isinstance(element.tag, str) or not element.tag.startswith(Q):
        raise ValueError('Unsupported XML namespace or node')
    return element.tag[len(Q):]


def _one(parent, tag):
    found = parent.findall(Q + tag)
    if len(found) != 1:
        raise ValueError('Expected one ' + tag)
    return found[0]


def _uint(value, positive=False):
    if not isinstance(value, str) or not re.fullmatch(r'0|[1-9][0-9]*', value):
        raise ValueError('Invalid unsigned integer')
    result = int(value)
    if positive and not result:
        raise ValueError('Expected positive integer')
    return result


def _numbers(element, count=None, integer=False):
    parts = (element.text or '').split()
    if count is not None and len(parts) != count:
        raise ValueError('Numeric count mismatch in ' + _tag(element))
    if integer:
        return [_uint(x) for x in parts]
    try:
        values = [float(x) for x in parts]
    except (ValueError, OverflowError) as exc:
        raise ValueError('Malformed numeric payload') from exc
    if not all(math.isfinite(x) for x in values):
        raise ValueError('Nonfinite numeric payload')
    return values


def _parse(data):
    if not isinstance(data, bytes) or len(data) > MAX_BYTES:
        raise ValueError('Expected bounded XML bytes')
    # Reject constructs ElementTree would otherwise drop, expand or normalize.
    # Only UTF-8 is accepted so a UTF-16 declaration cannot bypass this check.
    try:
        text = data.decode('utf-8')
    except UnicodeError as exc:
        raise ValueError('Only UTF-8 XML accepted') from exc
    if '\x00' in text or '<!' in text or re.search(r'<\?(?!xml\s)', text):
        raise ValueError('DTD, entities, CDATA, comments and processing instructions unsupported')
    declaration = re.match(r'\ufeff?<\?xml\s+([^?]*)\?>', text)
    if declaration:
        encoding = re.search(r'encoding\s*=\s*[\"\']([^\"\']+)', declaration[1])
        if encoding and encoding[1].lower().replace('-', '') != 'utf8':
            raise ValueError('Only UTF-8 XML accepted')
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValueError('Malformed XML') from exc
    if _tag(root) != 'COLLADA' or root.attrib != {'version': '1.4.1'}:
        raise ValueError('Expected COLLADA 1.4.1')
    pending, element_count = [(root, 0)], 0
    while pending:
        element, depth = pending.pop()
        element_count += 1
        if depth > 128 or element_count > 250000:
            raise ValueError('XML hierarchy exceeds bounded converter limits')
        pending.extend((child, depth + 1) for child in element)
    ids = {}
    for element in root.iter():
        tag = _tag(element)
        if tag not in CHILDREN and tag not in LEAVES:
            raise ValueError('Unsupported COLLADA feature: ' + tag)
        if set(element.attrib) - ATTRS.get(tag, set()):
            raise ValueError('Unsupported attributes on ' + tag)
        if (REQUIRED_ATTRS.get(tag, set()) - set(element.attrib)
                and not (tag == 'source' and not element.attrib and not len(element))):
            raise ValueError('Missing required attributes on ' + tag)
        if any(_tag(child) not in CHILDREN.get(tag, set()) for child in element):
            raise ValueError('Unsupported child of ' + tag)
        if tag not in TEXT_LEAVES and (element.text or '').strip():
            raise ValueError('Unsupported mixed content in ' + tag)
        if tag == 'source' and len(element) and (element.text or '').strip():
            raise ValueError('Unsupported mixed content in geometry source')
        if (element.tail or '').strip():
            raise ValueError('Unsupported mixed-content tail')
        if 'id' in element.attrib:
            identity = element.attrib['id']
            if not NAME.fullmatch(identity) or identity in ids:
                raise ValueError('Invalid or duplicate XML ID')
            ids[identity] = element
    return root, ids


def _reference(ids, value, expected):
    if not isinstance(value, str) or not value.startswith('#'):
        raise ValueError('External or missing reference unsupported')
    target = ids.get(value[1:])
    if target is None or _tag(target) != expected:
        raise ValueError('Unresolved or incorrectly typed local reference: ' + value)
    return target


def _image_dependencies(root):
    return sorted({(_one(image, 'init_from').text or '').strip()
                   for image in _one(root, 'library_images')})


def _validate_effect_chain(common, lambert, ids):
    """Validate the observed two-SID sampler chain without changing any SID.

    Image URI text is protected, not silently redirected. A dependency list
    deliberately includes absolute/authoring paths so callers cannot mistake
    successful XML preservation for self-contained packaging.
    """
    params = common.findall(Q + 'newparam')
    textures = lambert.findall(Q + 'diffuse/' + Q + 'texture')
    if not textures:
        if params or len(common) != 1:
            raise ValueError('Unused or unsupported effect parameters')
        return
    if len(textures) != 1 or len(params) != 2 or len(common) != 3:
        raise ValueError('Unsupported or ambiguous texture/sampler chain')
    scoped = {}
    for param in params:
        sid = param.get('sid')
        if not NAME.fullmatch(sid or '') or sid in scoped or len(param) != 1:
            raise ValueError('Ambiguous effect parameter SID')
        scoped[sid] = param[0]
    sampler = scoped.get(textures[0].get('texture'))
    if sampler is None or _tag(sampler) != 'sampler2D' or len(sampler) != 1:
        raise ValueError('Unresolved texture sampler')
    sampler_source = _one(sampler, 'source')
    if sampler_source.attrib or len(sampler_source):
        raise ValueError('Unsupported sampler source')
    surface = scoped.get((sampler_source.text or '').strip())
    if surface is None or _tag(surface) != 'surface' or surface.get('type') != '2D' or len(surface) != 1:
        raise ValueError('Unresolved or unsupported sampler surface')
    image_id = (_one(surface, 'init_from').text or '').strip()
    if image_id not in ids or _tag(ids[image_id]) != 'image':
        raise ValueError('Unresolved surface image')
    if not textures[0].get('texcoord'):
        raise ValueError('Missing texture coordinate binding')


def source_material_names(source_bytes):
    """Return sorted original slots after full strict source validation."""
    root, ids = _parse(source_bytes)
    names = tuple(sorted(e.get('name') for e in _one(root, 'library_materials')))
    # Build a collision-free temporary map for semantic validation only.
    prefix = 'p24_inspection_'
    while any((prefix + str(i) + suffix) in ids
              for i in range(len(names)) for suffix in ('', '-material', '-effect')):
        prefix += '_'
    mapping = {name: prefix + str(i) for i, name in enumerate(names)}
    _validate(root, ids, mapping)
    _identity_spans(source_bytes, root, mapping)
    return names


def inspect_dae(source_bytes):
    """Pure read-only source metadata; native compatibility remains Unknown."""
    names = source_material_names(source_bytes)
    root, _ = _parse(source_bytes)
    return dict(converter_version=VERSION, source_material_names=list(names),
                source_sha256=hashlib.sha256(source_bytes).hexdigest(),
                source_bytes=len(source_bytes), maximum_bytes=MAX_BYTES,
                primitive_counts={tag: len(list(root.iter(Q + tag)))
                                  for tag in ('triangles', 'lines', 'polylist')},
                external_dae_dependencies=_image_dependencies(root),
                native_compatibility='Unknown')


def _validate(root, ids, slot_map):
    if not isinstance(slot_map, dict) or not slot_map:
        raise ValueError('A complete explicit slot map is required')
    if not all(isinstance(k, str) and isinstance(v, str) and
               NAME.fullmatch(k) and NAME.fullmatch(v) and k != v
               for k, v in slot_map.items()):
        raise ValueError('Material identities must be distinct safe XML names')
    if len(set(slot_map.values())) != len(slot_map):
        raise ValueError('Material aliasing unsupported')
    required = {'asset', 'library_effects', 'library_images', 'library_materials',
                'library_geometries', 'library_visual_scenes', 'scene'}
    if {_tag(e) for e in root} != required or len(root) != len(required):
        raise ValueError('Unsupported or repeated COLLADA libraries')
    asset = _one(root, 'asset')
    unit = _one(asset, 'unit')
    if unit.get('meter') != '1' or (_one(asset, 'up_axis').text or '').strip() != 'Z_UP':
        raise ValueError('Only observed meter/Z_UP dialect supported')
    materials = list(_one(root, 'library_materials'))
    if {e.get('name') for e in materials} != set(slot_map) or len(materials) != len(slot_map):
        raise ValueError('Slot map must exactly cover material identities')
    effects = list(_one(root, 'library_effects'))
    if len(effects) != len(materials):
        raise ValueError('Shared or unused effects unsupported')
    for image in _one(root, 'library_images'):
        if len(image) != 1 or not (_one(image, 'init_from').text or '').strip():
            raise ValueError('Unsupported image reference')
    seen_effects = set()
    for material in materials:
        name = material.get('name')
        if material.attrib != {'id': name + '-material', 'name': name}:
            raise ValueError('Unsupported exporter material identity shape')
        effect = _reference(ids, _one(material, 'instance_effect').get('url'), 'effect')
        if len(material) != 1 or effect.get('id') != name + '-effect':
            raise ValueError('Unsupported material/effect relationship')
        seen_effects.add(effect.get('id'))
        common = _one(effect, 'profile_COMMON')
        technique = _one(common, 'technique')
        lambert = _one(technique, 'lambert')
        if len(effect) != 1 or len(technique) != 1:
            raise ValueError('Unsupported effect structure')
        _validate_effect_chain(common, lambert, ids)
        if len({_tag(field) for field in lambert}) != len(lambert):
            raise ValueError('Ambiguous duplicate Lambert field')
        for field in lambert:
            if _tag(field) == 'diffuse' and field.find(Q + 'texture') is not None:
                if len(field) != 1:
                    raise ValueError('Ambiguous diffuse texture')
                continue
            child = _one(field, 'color' if _tag(field) in {'diffuse', 'emission'} else 'float')
            if len(field) != 1:
                raise ValueError('Unsupported Lambert field')
            _numbers(child, 4 if _tag(child) == 'color' else 1)
    if len(seen_effects) != len(effects):
        raise ValueError('Shared or unused effects unsupported')
    destination_ids = {name + suffix for name in slot_map.values()
                       for suffix in ('-material', '-effect')}
    if destination_ids & set(ids) or set(slot_map.values()) & (set(slot_map) | set(ids)):
        raise ValueError('Generated identities collide with existing identities')
    symbol_ids = {name + '-material' for name in slot_map}
    geometry_symbols = {}
    for geometry in _one(root, 'library_geometries'):
        mesh = _one(geometry, 'mesh')
        if len(geometry) != 1:
            raise ValueError('Unsupported geometry structure')
        source_counts, source_shapes = {}, {}
        for source in mesh.findall(Q + 'source'):
            array = _one(source, 'float_array')
            values = _numbers(array, _uint(array.get('count')))
            tc = _one(source, 'technique_common')
            accessor = _one(tc, 'accessor')
            if len(source) != 2 or len(tc) != 1 or _reference(ids, accessor.get('source'), 'float_array') is not array:
                raise ValueError('Unsupported source/accessor relationship')
            count = _uint(accessor.get('count'))
            stride = _uint(accessor.get('stride'), positive=True)
            if count * stride != len(values) or len(accessor) != stride:
                raise ValueError('Accessor extent/stride mismatch')
            if any(p.get('type') != 'float' for p in accessor):
                raise ValueError('Unsupported accessor scalar type')
            source_counts[source.get('id')] = count
            source_shapes[source.get('id')] = tuple(p.get('name') for p in accessor)
        vertices = _one(mesh, 'vertices')
        if len(vertices) != 1 or vertices[0].attrib.keys() != {'semantic', 'source'} or vertices[0].get('semantic') != 'POSITION':
            raise ValueError('Only single POSITION vertices supported')
        position = _reference(ids, vertices[0].get('source'), 'source')
        if position.get('id') not in source_counts:
            raise ValueError('Cross-geometry positions unsupported')
        source_counts[vertices.get('id')] = source_counts[position.get('id')]
        source_shapes[vertices.get('id')] = source_shapes[position.get('id')]
        if source_shapes[vertices.get('id')] != ('X', 'Y', 'Z'):
            raise ValueError('Unsupported POSITION accessor components')
        symbols = set()
        primitives = [e for e in mesh if _tag(e) in {'triangles', 'lines', 'polylist'}]
        for primitive in primitives:
            kind = _tag(primitive)
            symbol = primitive.get('material')
            if kind != 'lines':
                if symbol not in symbol_ids:
                    raise ValueError('Unsupported primitive material symbol')
                symbols.add(symbol)
            inputs = primitive.findall(Q + 'input')
            if not inputs or len(primitive) != len(inputs) + (2 if kind == 'polylist' else 1):
                raise ValueError('Unsupported primitive structure')
            offsets = []
            semantic_sets = set()
            for item in inputs:
                semantic = item.get('semantic')
                if semantic not in {'VERTEX', 'NORMAL', 'TEXCOORD', 'COLOR'}:
                    raise ValueError('Unsupported primitive semantic')
                semantic_set = (semantic, _uint(item.get('set', '0')))
                if semantic_set in semantic_sets:
                    raise ValueError('Ambiguous duplicate primitive semantic/set')
                semantic_sets.add(semantic_set)
                target = _reference(ids, item.get('source'), 'vertices' if semantic == 'VERTEX' else 'source')
                if target.get('id') not in source_counts:
                    raise ValueError('Cross-geometry input unsupported')
                expected_shape = {'VERTEX': ('X', 'Y', 'Z'),
                                  'NORMAL': ('X', 'Y', 'Z'),
                                  'TEXCOORD': ('S', 'T'),
                                  'COLOR': ('R', 'G', 'B', 'A')}[semantic]
                if source_shapes[target.get('id')] != expected_shape:
                    raise ValueError('Unsupported primitive accessor components')
                offsets.append(_uint(item.get('offset')))
                if 'set' in item.attrib:
                    _uint(item.get('set'))
            if sum(i.get('semantic') == 'VERTEX' for i in inputs) != 1:
                raise ValueError('Expected one VERTEX input')
            stride = max(offsets) + 1
            if set(offsets) != set(range(stride)):
                raise ValueError('Sparse triangle input offsets unsupported')
            count = _uint(primitive.get('count'))
            if kind == 'polylist':
                vertex_counts = _numbers(_one(primitive, 'vcount'), count, integer=True)
                if any(n < 3 for n in vertex_counts):
                    raise ValueError('Degenerate polylist vertex count')
                index_count = sum(vertex_counts) * stride
            else:
                index_count = count * (2 if kind == 'lines' else 3) * stride
            indices = _numbers(_one(primitive, 'p'), index_count, integer=True)
            for item, offset in zip(inputs, offsets):
                if any(index >= source_counts[item.get('source')[1:]] for index in indices[offset::stride]):
                    raise ValueError('Primitive index outside accessor extent')
        if not primitives:
            raise ValueError('Geometry without supported primitives unsupported')
        geometry_symbols[geometry.get('id')] = symbols
    if not geometry_symbols:
        raise ValueError('No geometry')
    for node in root.iter(Q + 'node'):
        if node.get('type') != 'NODE':
            raise ValueError('Only static NODE scene hierarchy supported')
        for matrix in node.findall(Q + 'matrix'):
            _numbers(matrix, 16)
    instances = list(root.iter(Q + 'instance_geometry'))
    for instance in instances:
        geometry = _reference(ids, instance.get('url'), 'geometry')
        binding = _one(instance, 'bind_material')
        tc = _one(binding, 'technique_common')
        if len(instance) != 1 or len(binding) != 1:
            raise ValueError('Unsupported geometry instance binding')
        bindings = list(tc)
        if {_tag(e) for e in bindings} != {'instance_material'}:
            raise ValueError('Geometry material binding coverage mismatch')
        binding_symbols = {e.get('symbol') for e in bindings}
        # One actual asset carries an unused, explicit material binding. Keep
        # it exactly; every used primitive still needs a unique typed target.
        if len(binding_symbols) != len(bindings) or not geometry_symbols[geometry.get('id')] <= binding_symbols:
            raise ValueError('Geometry material symbol coverage mismatch')
        for binding in bindings:
            target = _reference(ids, binding.get('target'), 'material')
            if binding.get('symbol') != target.get('id'):
                raise ValueError('Unsupported nonidentity instance symbol binding')
            for vertex in binding:
                if vertex.get('input_semantic') != 'TEXCOORD':
                    raise ValueError('Unsupported bound vertex semantic')
                _uint(vertex.get('input_set'))
    if not instances:
        raise ValueError('No static geometry instances')
    scene = _one(root, 'scene')
    if len(scene) != 1:
        raise ValueError('Unsupported scene structure')
    _reference(ids, _one(scene, 'instance_visual_scene').get('url'), 'visual_scene')
    return materials


def _approved_attribute(tag, key, value, slot_map):
    """Verifier's narrow identity rules; never use general string replacement."""
    for old, new in slot_map.items():
        if tag == 'material' and key == 'name' and value == old:
            return new
        if tag == 'material' and key == 'id' and value == old + '-material':
            return new + '-material'
        if tag == 'effect' and key == 'id' and value == old + '-effect':
            return new + '-effect'
        if tag == 'instance_effect' and key == 'url' and value == '#' + old + '-effect':
            return '#' + new + '-effect'
        if tag in {'triangles', 'polylist'} and key == 'material' and value == old + '-material':
            return new + '-material'
        if tag == 'instance_material' and key == 'symbol' and value == old + '-material':
            return new + '-material'
        if tag == 'instance_material' and key == 'target' and value == '#' + old + '-material':
            return '#' + new + '-material'
    return value


def _start_tag_spans(data, offset):
    """Lex one parser-identified start tag, without searching/replacing text.

    Expat supplies the exact UTF-8 byte offset of '<'. XML well-formedness is
    separately checked by both parsers; this deliberately bounded lexer only
    locates the quoted attribute values of the observed ASCII-name dialect.
    """
    whitespace = b' \t\r\n'
    name_bytes = b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_:.-'
    if data[offset:offset + 1] != b'<':
        raise ValueError('Ambiguous XML start-tag byte offset')
    cursor = offset + 1

    def name_at(index):
        start = index
        while index < len(data) and data[index] in name_bytes:
            index += 1
        if index == start:
            raise ValueError('Unsupported XML lexical name')
        return data[start:index].decode('ascii'), index

    tag, cursor = name_at(cursor)
    attributes = {}
    while cursor < len(data):
        before_space = cursor
        while cursor < len(data) and data[cursor] in whitespace:
            cursor += 1
        if data[cursor:cursor + 2] == b'/>' or data[cursor:cursor + 1] == b'>':
            return tag, attributes
        if cursor == before_space:
            raise ValueError('Ambiguous XML attribute boundary')
        name, cursor = name_at(cursor)
        if name in attributes:
            raise ValueError('Ambiguous duplicate XML attribute')
        while cursor < len(data) and data[cursor] in whitespace:
            cursor += 1
        if data[cursor:cursor + 1] != b'=':
            raise ValueError('Unsupported XML attribute assignment')
        cursor += 1
        while cursor < len(data) and data[cursor] in whitespace:
            cursor += 1
        quote = data[cursor:cursor + 1]
        if quote not in (b'"', b"'"):
            raise ValueError('Expected quoted XML attribute')
        start = cursor + 1
        end = data.find(quote, start)
        if end < 0:
            raise ValueError('Unterminated XML attribute')
        attributes[name] = (start, end, quote.decode('ascii'))
        cursor = end + 1
    raise ValueError('Unterminated XML start tag')


def _identity_spans(data, root, slot_map):
    """Locate the unique, typed, exact lexical identities authorized to change.

    Prefix spelling is not normalized: only the observed unprefixed COLLADA
    elements with one root default declaration and optional unused xsi
    declaration are supported. Other namespace constructs fail closed.
    """
    records = []
    parser = expat.ParserCreate()

    def start_element(name, attributes):
        lexical_name, spans = _start_tag_spans(data, parser.CurrentByteIndex)
        if lexical_name != name or set(spans) != set(attributes):
            raise ValueError('Ambiguous XML parser/lexical attribute targets')
        records.append((name, attributes, spans))

    parser.StartElementHandler = start_element
    try:
        parser.Parse(data, True)
    except expat.ExpatError as exc:
        raise ValueError('Malformed XML during attribute-span validation') from exc
    elements = list(root.iter())
    if len(records) != len(elements):
        raise ValueError('Ambiguous XML parser/lexical element correspondence')
    paths = {}

    def index_paths(element, path):
        paths[id(element)] = path
        for index, child in enumerate(element):
            index_paths(child, path + '/' + _tag(child) + '[' + str(index) + ']')

    index_paths(root, '/COLLADA')
    edits = []
    for index, (element, (name, attributes, spans)) in enumerate(zip(elements, records)):
        if name != _tag(element) or ':' in name:
            raise ValueError('Only source default namespace with unprefixed elements supported')
        namespace_keys = {key for key in attributes if key == 'xmlns' or key.startswith('xmlns:')}
        if index == 0:
            if namespace_keys - {'xmlns', 'xmlns:xsi'} or attributes.get('xmlns') != NS:
                raise ValueError('Only observed root default COLLADA namespace supported')
            if 'xmlns:xsi' in attributes and attributes['xmlns:xsi'] != 'http://www.w3.org/2001/XMLSchema-instance':
                raise ValueError('Unsupported xsi namespace declaration')
            for key in namespace_keys:
                start, end, _ = spans[key]
                if data[start:end] != attributes[key].encode('utf-8'):
                    raise ValueError('Encoded namespace declaration unsupported')
        elif namespace_keys:
            raise ValueError('Nested namespace declarations unsupported')
        ordinary = {key: value for key, value in attributes.items() if key not in namespace_keys}
        if ordinary != element.attrib or any(':' in key for key in ordinary):
            raise ValueError('Ambiguous XML semantic/lexical attribute correspondence')
        for key, original in element.attrib.items():
            expected = _approved_attribute(_tag(element), key, original, slot_map)
            if expected == original:
                continue
            start, end, quote = spans[key]
            raw = data[start:end]
            # Entity spelling and XML attribute normalization must never make
            # one semantic identity correspond to a surprising lexical span.
            if b'&' in raw or raw != original.encode('utf-8'):
                raise ValueError('Encoded or normalized material identity attribute unsupported')
            edits.append(dict(path=paths[id(element)], attribute=key,
                              source=original, generated=expected,
                              source_start=start, source_end=end, quote=quote))
    if not edits:
        raise ValueError('No uniquely identified material attribute targets')
    edits.sort(key=lambda item: item['source_start'])
    previous_end = 0
    shift = 0
    for edit in edits:
        if edit['source_start'] < previous_end:
            raise ValueError('Ambiguous overlapping material attribute targets')
        edit['generated_start'] = edit['source_start'] + shift
        edit['generated_end'] = edit['generated_start'] + len(edit['generated'].encode('utf-8'))
        shift += len(edit['generated'].encode('utf-8')) - (edit['source_end'] - edit['source_start'])
        previous_end = edit['source_end']
    return edits


def _apply_spans(source, edits):
    chunks = []
    cursor = 0
    for edit in edits:
        chunks.append(source[cursor:edit['source_start']])
        chunks.append(edit['generated'].encode('utf-8'))
        cursor = edit['source_end']
    chunks.append(source[cursor:])
    return b''.join(chunks)


def _image_uri_spans(data, root, uri_map):
    """Locate only image/init_from text, never sampler/surface or other text."""
    if uri_map is None:
        return []
    if not isinstance(uri_map, dict):
        raise ValueError('Expected explicit image URI map')
    available = set(_image_dependencies(root))
    for old, new in uri_map.items():
        if not isinstance(old, str) or old not in available or not isinstance(new, str) or old == new:
            raise ValueError('Unknown or ambiguous image URI map entry')
        if (not re.fullmatch(r'/?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*', new)
                or any(part in {'.', '..'} for part in new.split('/'))):
            raise ValueError('Unsafe generated image URI')
    if not uri_map:
        return []
    parser = expat.ParserCreate()
    stack, records = [], []

    def start(name, attrs):
        offset = parser.CurrentByteIndex
        if name == 'init_from' and stack and stack[-1][0] == 'image':
            lexical, spans = _start_tag_spans(data, offset)
            if lexical != 'init_from' or spans or attrs:
                raise ValueError('Ambiguous image URI text boundary')
            text_start = data.find(b'>', offset) + 1
        else:
            text_start = None
        stack.append((name, text_start))

    def end(name):
        opening, text_start = stack.pop()
        if opening != name:
            raise ValueError('Ambiguous image URI parser correspondence')
        if text_start is not None:
            records.append((text_start, parser.CurrentByteIndex))

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    try:
        parser.Parse(data, True)
    except expat.ExpatError as exc:
        raise ValueError('Malformed XML during image URI span validation') from exc
    elements = [_one(image, 'init_from') for image in _one(root, 'library_images')]
    if len(elements) != len(records):
        raise ValueError('Ambiguous image URI text correspondence')
    result = []
    for index, (element, (start, finish)) in enumerate(zip(elements, records)):
        original = element.text or ''
        if original not in uri_map:
            continue
        raw = data[start:finish]
        if (len(element) or b'&' in raw or b'<' in raw
                or raw != original.encode('utf-8') or original != original.strip()):
            raise ValueError('Encoded or normalized image URI text unsupported')
        result.append(dict(path='/COLLADA/library_images/image[' + str(index) + ']/init_from/text()',
                           text_kind='image_uri', source=original, generated=uri_map[original],
                           source_start=start, source_end=finish))
    if set(uri_map) != {edit['source'] for edit in result}:
        raise ValueError('No exact image URI text target for map entry')
    return result


def _authorized_spans(source_bytes, source, slot_map, uri_map):
    attributes = _identity_spans(source_bytes, source, slot_map)
    image_uris = _image_uri_spans(source_bytes, source, uri_map)
    combined = sorted(attributes + image_uris, key=lambda edit: edit['source_start'])
    shift = previous_end = 0
    for edit in combined:
        if edit['source_start'] < previous_end:
            raise ValueError('Overlapping authorized XML value spans')
        edit['generated_start'] = edit['source_start'] + shift
        edit['generated_end'] = edit['generated_start'] + len(edit['generated'].encode('utf-8'))
        shift += len(edit['generated'].encode('utf-8')) - (edit['source_end'] - edit['source_start'])
        previous_end = edit['source_end']
    return attributes, image_uris, combined


def verify_dae(source_bytes, generated_bytes, slot_map, uri_map=None):
    """Verify all XML values against the explicit identity-only contract.

    Raises ValueError for unsupported sources or any unapproved generated
    change, including numerically equivalent formatting changes to arrays.
    This proves XML preservation only; imported engine geometry/physics and
    actual rendering remain unverified until targeted runtime tests.
    """
    source, ids = _parse(source_bytes)
    _validate(source, ids, slot_map)
    spans, image_spans, authorized_spans = _authorized_spans(source_bytes, source, slot_map, uri_map)
    generated, generated_ids = _parse(generated_bytes)
    inverse = {v: k for k, v in slot_map.items()}
    _validate(generated, generated_ids, inverse)
    changes = []

    def walk(old, new, path, parent_tag=None):
        if old.tag != new.tag or len(old) != len(new):
            raise ValueError('Hierarchy/topology changed at ' + path)
        expected_text = old.text
        if parent_tag == 'image' and _tag(old) == 'init_from':
            expected_text = (uri_map or {}).get(old.text, old.text)
        if expected_text != new.text or old.tail != new.tail:
            raise ValueError('Text/numerical payload changed at ' + path)
        if set(old.attrib) != set(new.attrib):
            raise ValueError('Attribute structure changed at ' + path)
        for key, original in old.attrib.items():
            expected = _approved_attribute(_tag(old), key, original, slot_map)
            if new.get(key) != expected:
                raise ValueError('Unapproved attribute change at ' + path + '/@' + key)
            if expected != original:
                changes.append(dict(path=path, attribute=key, source=original, generated=expected))
        for i, (a, b) in enumerate(zip(old, new)):
            walk(a, b, path + '/' + _tag(a) + '[' + str(i) + ']', _tag(old))

    walk(source, generated, '/COLLADA')
    if generated_bytes != _apply_spans(source_bytes, authorized_spans):
        raise ValueError('Unapproved lexical change outside authorized attribute-value spans')
    payloads = [e for e in source.iter() if _tag(e) in {'float_array', 'p', 'vcount', 'matrix'}]
    digest = hashlib.sha256()
    for element in payloads:
        digest.update((_tag(element) + '\0' + (element.text or '') + '\0').encode('utf-8'))
    return dict(status='Verified by test: identity-only XML preservation; runtime Unknown',
                converter_version=VERSION, native_compatibility='Unknown',
                source_material_names=sorted(slot_map),
                primitive_counts={tag: len(list(source.iter(Q + tag)))
                                  for tag in ('triangles', 'lines', 'polylist')},
                source_sha256=hashlib.sha256(source_bytes).hexdigest(),
                generated_sha256=hashlib.sha256(generated_bytes).hexdigest(),
                slot_map=dict(sorted(slot_map.items())), changes=changes,
                attribute_value_spans=spans,
                image_uri_map=dict(sorted((uri_map or {}).items())),
                image_uri_text_spans=image_spans,
                authorized_value_spans=authorized_spans,
                byte_preservation='All source bytes outside the authorized attribute-value and image-URI-text spans are identical',
                namespace_preservation='Original default namespace and namespace declaration bytes preserved',
                element_count=sum(1 for _ in source.iter()),
                protected_numeric_payload_sha256=digest.hexdigest(),
                numerical_payload_count=len(payloads),
                source_external_dae_dependencies=_image_dependencies(source),
                external_dae_dependencies=_image_dependencies(generated),
                required_runtime_materials=sorted(slot_map.values()),
                runtime_material_definition_preservation='Caller responsibility; not inferred from embedded Lambert defaults',
                limitations=['Only observed COLLADA 1.4.1 meter/Z_UP static triangles/lines/polylist dialect',
                             'Image/sampler chains preserved; caller must close declared image dependencies',
                             'Polylist retained exactly; native triangulation semantics Unknown',
                             'Not proof of BeamNG material resolution, imported geometry or physical contact'])


def convert_dae(source_bytes, slot_map, uri_map=None):
    """Return (derived XML bytes, verification report), without source writes."""
    source, ids = _parse(source_bytes)
    _validate(source, ids, slot_map)
    # No XML serialization: only exact values in parser-identified start-tag
    # attributes are replaced. Parsing/semantic verification remains separate.
    _, _, spans = _authorized_spans(source_bytes, source, slot_map, uri_map)
    output = _apply_spans(source_bytes, spans)
    return output, verify_dae(source_bytes, output, slot_map, uri_map)

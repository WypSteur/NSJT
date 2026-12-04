"""Independent read-only QA helpers; no project converter calls or profile writes."""
import hashlib,json,zipfile
import xml.etree.ElementTree as ET
from xml.parsers import expat

Q='{http://www.collada.org/2005/11/COLLADASchema}'

def digest(b):return hashlib.sha256(b).hexdigest()

def lexical_attributes(data):
    result=[]
    p=expat.ParserCreate();p.ordered_attributes=True
    def start(name,attrs):
        i=p.CurrentByteIndex
        assert data[i:i+1]==b'<'
        i+=1
        while data[i:i+1] not in (b' ',b'\t',b'\r',b'\n',b'/',b'>'):i+=1
        spans={}
        while True:
            while data[i:i+1] in (b' ',b'\t',b'\r',b'\n'):i+=1
            if data[i:i+1] in (b'>',b'/'):break
            a=i
            while data[i:i+1] not in (b'=',b' ',b'\t',b'\r',b'\n'):i+=1
            key=data[a:i].decode()
            while data[i:i+1] in (b' ',b'\t',b'\r',b'\n'):i+=1
            assert data[i:i+1]==b'=';i+=1
            while data[i:i+1] in (b' ',b'\t',b'\r',b'\n'):i+=1
            quote=data[i:i+1];assert quote in (b'"',b"'");i+=1;a=i
            i=data.index(quote,i)
            assert key not in spans
            spans[key]=(a,i,data[a:i]);i+=1
        result.append((name,spans))
    p.StartElementHandler=start;p.Parse(data,True)
    return result

def check_dae(source,generated,mapping):
    old=ET.fromstring(source);new=ET.fromstring(generated)
    assert old.tag==new.tag==Q+'COLLADA'
    left=list(old.iter());right=list(new.iter());assert len(left)==len(right)
    lex=lexical_attributes(source);assert len(lex)==len(left)
    replacements=[]
    change_counts={}
    def expected(tag,key,value):
        for a,b in mapping.items():
            if (tag,key)==('material','name') and value==a:return b
            if (tag,key) in [('material','id'),('triangles','material'),('instance_material','symbol')] and value==a+'-material':return b+'-material'
            if (tag,key)==('effect','id') and value==a+'-effect':return b+'-effect'
            if (tag,key)==('instance_effect','url') and value=='#'+a+'-effect':return '#'+b+'-effect'
            if (tag,key)==('instance_material','target') and value=='#'+a+'-material':return '#'+b+'-material'
        return value
    for n,(a,b) in enumerate(zip(left,right)):
        assert a.tag==b.tag and len(a)==len(b) and a.text==b.text and a.tail==b.tail
        assert a.attrib.keys()==b.attrib.keys()
        tag=a.tag.split('}')[-1]
        for key,val in a.attrib.items():
            wanted=expected(tag,key,val);assert b.get(key)==wanted,(tag,key,val,b.get(key))
            if wanted!=val:
                start,end,raw=lex[n][1][key];assert raw==val.encode()
                replacements.append((start,end,wanted.encode()))
                change_counts[tag+'/'+key]=change_counts.get(tag+'/'+key,0)+1
    chunks=[];cursor=0
    for start,end,value in sorted(replacements):
        assert start>=cursor;chunks.extend([source[cursor:start],value]);cursor=end
    chunks.append(source[cursor:]);assert b''.join(chunks)==generated
    ids={}
    for e in new.iter():
        if 'id' in e.attrib:assert e.get('id') not in ids;ids[e.get('id')]=e
    refs=0
    for e in new.iter():
        for key in ('url','target','source'):
            value=e.get(key)
            if value and value.startswith('#'):assert value[1:] in ids;refs+=1
    assert {e.get('name') for e in new.iter(Q+'material')}==set(mapping.values())
    return {'source_sha256':digest(source),'generated_sha256':digest(generated),'elements':len(left),'authorized_attribute_spans':len(replacements),'attribute_change_counts':change_counts,'all_other_bytes_identical':True,'local_references_resolve':refs,'unique_ids':len(ids)}

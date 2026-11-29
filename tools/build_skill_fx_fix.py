"""Apply reviewed lifecycle defaults and a UCC-compiled child cleanup method.

Does not recompile game packages or deploy files. Existing object/name indices,
imports, GUIDs, layouts, particle/mesh/material serials remain unchanged.
Missing scalar-property names are appended without renumbering existing names.
"""
from pathlib import Path
import json,struct,hashlib,re,argparse
import numpy as np
from skill_fx.package import Package,compact,emit,function,Bytecode

def digest(b):return hashlib.sha256(b).hexdigest()
def encode(data,key):
    a=np.frombuffer(data,dtype=np.uint8)
    return ((a^np.resize(np.frombuffer(key,dtype=np.uint8),len(a)))+np.resize(np.arange(79,dtype=np.uint8),len(a))).tobytes()

def build(root):
    w=root/'.bug-work/SkillFxFix';audit=root/'.bug-work/SkillFxAudit'
    definitions=Path(__file__).resolve().parent/'skill_fx'
    policy=json.loads((definitions/'lifecycle_policy.json').read_text('utf-8'))
    inventory=json.loads((audit/'inventory.json').read_text('utf-8'))
    key=bytes.fromhex(json.loads((root/'.bug-work/V3/resource-codec.json').read_text())['key'])
    sdkkey=bytes.fromhex('15 79 98 A8 29 B9 D9 8E 8F 7A 98 23 98 58 39 10 E0 F8 B8 C8 A8 D8 F8 39 20 E8 39 A0 92 57 81 90 DF 8B 82 83 D9 F7 98 C9 73 25 03 98 91 27 A8 78 E8 D8 B7 83 28 C8 34 8F 87 39 F7 83 9A 9E 87 89 F9 C9 E8 F7 23 61 78 57 9A 78 B9 8C 87 23 90 18 38 34 82 98 48 39 7A 87 B8 7C 8D 89 E8 F7 38 29 19 82 73 84')
    # UCC output uses the SDK codec, while reviewed plain packages are standard.
    donorraw=(w/'sdk/Bin/FxCleanupDonor.u').read_bytes()
    a=np.frombuffer(donorraw,dtype=np.uint8);donorplain=donorraw if donorraw[:4]==bytes.fromhex('c1832a9e') else ((a-np.resize(np.arange(79,dtype=np.uint8),len(a)))^np.resize(np.frombuffer(sdkkey,dtype=np.uint8),len(a))).tobytes()
    donor=Package(donorplain);de,ds,dc,body,reader=function(donor,'FxCleanupDonor.Destroyed')
    records=[];sources=[]
    for package in sorted({x['class_name'].split('.')[0] for x in policy}|{'Sephiroth'}):
        src=(root/'.bug-work/V3/candidate/Sephiroth.u') if package=='Sephiroth' else audit/'plain'/(package+'.u')
        p=Package(src.read_bytes());patches={};class_edits=[]
        expected='0621818fffa39ec98394f3e6cab19093bddca96b0237e24fdaa46e9c5fb48f5b' if package=='Sephiroth' else next(x['sha256'] for x in inventory['packages'] if x['package']==package)
        assert digest(encode(p.d,key))==expected,('baseline changed',package)
        names={n:i for i,(n,_) in enumerate(p.names)}
        extra_names=[]
        if any(x['auto_destroy'] and x['class_name'].startswith(package+'.') for x in policy) and 'AutoDestroy' not in names:
            names['AutoDestroy']=len(p.names);extra_names.append(('AutoDestroy',p.names[names['LifeSpan']][1]))
        for item in (x for x in policy if x['class_name'].startswith(package+'.')):
            cls=item['class_name'].split('.')[1];e=p.export(cls);serial=p.serial(e);term=compact(names['None']);assert serial.endswith(term)
            # The reviewed 47 class exports do not carry a LifeSpan/AutoDestroy
            # override. Append scalar tags before the final defaults terminator.
            extra=compact(names['LifeSpan'])+b'\x24'+struct.pack('<f',item['lifespan'])
            if item['auto_destroy']:extra+=compact(names['AutoDestroy'])+b'\x83'
            patches[e['index']]=serial[:-len(term)]+extra+term
            class_edits.append(dict(**item,added_default_tag_hex=extra.hex()))
            text=(audit/'exported'/package/(cls+'.uc')).read_text('utf-8')
            pos=text.rfind('}');assert pos>=0
            addition='     // One-shot lifecycle: bounded fallback for inactive/empty effects.\n'
            if item['auto_destroy']:addition+='     AutoDestroy=True\n'
            addition+='     LifeSpan='+format(item['lifespan'],'.6f')+'\n'
            updated=re.sub(r'[ \t]+(?=\n|$)','',text[:pos]+addition+text[pos:])
            target=root/'GIT'/package/'Classes'/(cls+'.uc');target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():
                current=re.sub(r'[ \t]+(?=\n|$)','',target.read_text('utf-8'))
                assert current in (re.sub(r'[ \t]+(?=\n|$)','',text),updated),('unrelated source change',target)
            sources.append((target,updated))
        if package=='Sephiroth':
            e,size_at,code_at,old,oldreader=function(p,'MagicSplash.Destroyed')
            lookup={p.resolve(x['index']).casefold():x['index'] for x in p.exports}
            lookup.update({p.resolve(-i-1).casefold():-i-1 for i in range(len(p.imports))})
            remaps=[]
            for n in reader.nodes:
                if 'ref' not in n:continue
                if n['op'] in (0x1b,0x21,0x38):
                    name=donor.names[n['ref']][0];assert name in names;ref=names[name]
                else:
                    name=donor.resolve(n['ref'])
                    if name=='Sephiroth.MagicSplash.Destroyed':name='Engine.Actor.Destroyed'
                    elif name.startswith('Sephiroth.'):name=name[len('Sephiroth.'):]
                    assert name.casefold() in lookup,('new reference',name);ref=lookup[name.casefold()]
                start=n['start']+1;before=compact(n['ref']);assert body[start:start+len(before)]==before
                remaps.append((start,len(before),compact(ref)))
            mapped=bytearray(body)
            for start,count,data in reversed(remaps):mapped[start:start+count]=data
            assert Bytecode(mapped).all().mem==reader.mem
            serial=bytearray(p.serial(e)[:code_at])+mapped+p.serial(e)[-7:]
            struct.pack_into('<i',serial,size_at,reader.mem);patches[e['index']]=bytes(serial)
            text=p.export('MagicSplash.ScriptText');oldtext=p.serial(text);r=Package.__new__(Package);r.d=oldtext;r.o=0
            assert r.compact()==names['None'];r.take(8);count=r.compact();raw=r.take(count);assert raw[-1:]==b'\0' and r.o==len(oldtext)
            original=raw[:-1].decode('utf-8');start=original.index('event Destroyed()');brace=original.index('{',start);end=brace+1;depth=1
            while depth:depth+=(original[end]=='{')-(original[end]=='}');end+=1
            replacement=(definitions/'MagicSplash.Destroyed.uc').read_text('utf-8').strip().replace('\n','\r\n')
            updated=original[:start]+replacement+original[end:];rawnew=updated.encode('utf-8')
            patches[text['index']]=oldtext[:9]+compact(len(rawnew)+1)+rawnew+b'\0'
            target=root/'GIT/Sephiroth/Classes/MagicSplash.uc';current=target.read_text('utf-8')
            match=re.search(r'event Destroyed\(\)\s*\{.*?\n\}',current,re.S);assert match
            sources.append((target,current[:match.start()]+replacement.replace('\r\n','\n')+current[match.end():]))
        result=emit(p,patches,extra_names);q=Package(result)
        assert p.names+extra_names==q.names and p.imports==q.imports and len(p.exports)==len(q.exports) and p.d[36:52]==result[36:52]
        changed=[]
        for x,y in zip(p.exports,q.exports):
            assert all(x[k]==y[k] for k in ('class_index','super_index','outer','name_index','flags'))
            if p.serial(x)!=q.serial(y):changed.append(p.resolve(x['index']));assert x['index'] in patches
        assert len(changed)==len(patches)
        if package=='Sephiroth':assert function(p,'ClientController.SpawnFireEffect')[3]==function(q,'ClientController.SpawnFireEffect')[3]
        plain=w/'candidate/plain'/(package+'.u');plain.parent.mkdir(parents=True,exist_ok=True);plain.write_bytes(result)
        game=w/'candidate/Bin'/(package+'.spg');game.parent.mkdir(parents=True,exist_ok=True);game.write_bytes(encode(result,key))
        (w/'sdk/Bin'/(package+'.u')).write_bytes(encode(result,sdkkey))
        records.append(dict(package=package,input_plain_sha256=digest(p.d),output_sha256=digest(game.read_bytes()),changed_exports=changed,unchanged_export_count=len(p.exports)-len(changed),class_edits=class_edits,existing_name_indices_imports_layouts_guid_preserved=True,appended_names=[n for n,f in extra_names]))
    for target,text in sources:target.write_text(text,encoding='utf-8')
    manifest=dict(classes=47,packages=records,v3_target_guard_preserved=True,original_client_modified=False)
    (w/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({r['package']:r['changed_exports'] for r in records},ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);build(parser.parse_args().root)

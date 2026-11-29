"""Verify the frozen lifecycle patch, native contrasts and converter output."""
from pathlib import Path
import json,sys,hashlib,subprocess,shutil,re
ROOT=Path(__file__).resolve().parents[2];W=ROOT/'.bug-work/SkillFxFix';A=ROOT/'.bug-work/SkillFxAudit'
sys.path.insert(0,str(ROOT/'GIT/tools'))
from skill_fx.package import Package,function,compact

def sha(b):return hashlib.sha256(b).hexdigest()
def rows(path,prefix):
    return {r[1]:dict(x.split('=',1) for x in r[2:]) for line in path.read_text('utf-8').splitlines() if (r:=line.split('\t'))[0]==prefix}
def verify():
    manifest=json.loads((W/'build-manifest.json').read_text('utf-8'));policy=json.loads((W/'policy.json').read_text('utf-8'))
    baseline=rows(W/'baseline-native.tsv','BASELINE_TICKS');fixed=rows(W/'fx-fix-native.tsv','AFTER_TICKS');defaults=rows(W/'fx-fix-native.tsv','BEFORE_POST')
    end=(W/'fx-fix-native.tsv').read_text('utf-8').splitlines()[-1]
    assert end=='FX_FIX_DONE cases=49 child_cases=90 early_cases=17 fallback_cases=34 destroy_calls=370',end
    assert (W/'baseline-native.tsv').read_text('utf-8').splitlines()[-1].startswith('FX_BASELINE_DONE cases=49')
    for item in policy:
        n=item['class_name'];assert baseline[n]['deleted']=='0' and baseline[n]['ticks']=='600'
        assert fixed[n]['deleted']=='1' and int(fixed[n]['ticks'])<=int(item['lifespan']*10)+2
        assert abs(float(defaults[n]['life'])-item['lifespan'])<0.0001
        if item['emitter']:assert defaults[n]['auto']=='1'
    for name,ticks in [('RedFx.RED_FireBall_Explosion',5),('ActiveFx.Thrust_Casting',10)]:
        assert baseline[name]['ticks']==fixed[name]['ticks']==str(ticks)
    expected_classes={x['class_name'] for x in policy};actual_classes=set();unchanged=0
    for r in manifest['packages']:
        name=r['package'];src=ROOT/'.bug-work/V3/candidate/Sephiroth.u' if name=='Sephiroth' else A/'plain'/(name+'.u')
        p=Package(src.read_bytes());q=Package((W/'candidate/plain'/(name+'.u')).read_bytes())
        assert p.names==q.names[:len(p.names)] and p.imports==q.imports and p.d[36:52]==q.d[36:52]
        assert len(p.exports)==len(q.exports)
        changed=[]
        for before,after in zip(p.exports,q.exports):
            assert all(before[k]==after[k] for k in ('class_index','super_index','outer','name_index','flags'))
            if p.serial(before)!=q.serial(after):changed.append(p.resolve(before['index']))
            else:unchanged+=1
        assert changed==r['changed_exports']
        actual_classes.update(name+'.'+x for x in changed if '.' not in x)
        if name=='Sephiroth':
            assert set(changed)=={'MagicSplash.Destroyed','MagicSplash.ScriptText'}
            assert function(p,'ClientController.SpawnFireEffect')[3]==function(q,'ClientController.SpawnFireEffect')[3]
            fn=function(q,'MagicSplash.Destroyed');assert fn[-1].mem>function(p,'MagicSplash.Destroyed')[-1].mem
        assert sha((W/'candidate/Bin'/(name+'.spg')).read_bytes())==r['output_sha256']
    assert actual_classes==expected_classes
    inv=json.loads((A/'inventory.json').read_text('utf-8'))
    for record in inv['packages']:assert sha((ROOT/'原始凯旋原版客户端/EGClient/Bin'/(record['package']+'.spg')).read_bytes())==record['sha256']
    conv=W/'converter-check';(conv/'Bin').mkdir(parents=True,exist_ok=True)
    exe=ROOT/'.bug-work/V3/resourceconv/ResourceConv-Ys-HF-Max.exe';shutil.copy2(exe,conv/exe.name)
    for p in (W/'candidate/Bin').glob('*.spg'):shutil.copy2(p,conv/'Bin'/p.name)
    result=subprocess.run([str(conv/exe.name)],input=b'1\n',cwd=conv,capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
    (W/'converter.stdout').write_bytes(result.stdout+result.stderr);assert result.returncode==0
    for p in (W/'candidate/plain').glob('*.u'):assert (conv/'Bin'/p.name).read_bytes()==p.read_bytes()
    # Real UCC deserialization/export validates all modified defaults and classes.
    stage=W/'sdk/Bin';shutil.copy2(ROOT/'原始凯旋原版客户端/EGClient/Bin/Editor.dll',stage/'Editor.dll')
    for record in manifest['packages']:
        name=record['package'];out=W/'exported-fixed'/name;out.mkdir(parents=True,exist_ok=True)
        result=subprocess.run([str(stage/'UCC.exe'),'Editor.BatchExportCommandlet',name,'class','uc',str(out),'ini=Audit.ini','-unattended'],cwd=stage,capture_output=True,timeout=40,creationflags=subprocess.CREATE_NO_WINDOW)
        (W/(name+'.export.log')).write_bytes(result.stdout+result.stderr);assert result.returncode==0,(name,result.stdout[-1000:])
    for item in policy:
        package,name=item['class_name'].split('.');text=(W/'exported-fixed'/package/(name+'.uc')).read_text('utf-8').rsplit('defaultproperties',1)[-1]
        match=re.search(r'(?mi)^\s+LifeSpan=([\d.]+)',text);assert match and abs(float(match[1])-item['lifespan'])<0.0001,item
        if item['emitter']:assert re.search(r'(?mi)^\s+AutoDestroy=True',text)
    report=dict(passed=True,effect_classes=47,changed_packages=7,native_main_cases=49,native_baseline_cases=49,native_child_cleanup_cases=90,native_early_auto_destroy_cases=17,native_disabled_empty_fallback_cases=34,native_destroy_actor_calls=370,total_native_scenarios=190,real_destroy_actor_executed=True,source_particle_model_material_exports_unchanged=True,unchanged_exports=unchanged,v3_guard_bytecode_preserved=True,resourceconv_verified_packages=7,ucc_verified_packages=7,original_client_unchanged=True,full_gc_live_render_network_long_duration_verified=False)
    (W/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':verify()

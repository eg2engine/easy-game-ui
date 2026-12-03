"""Check that edits only replace the selected exports."""
from package_tools import parsed, unwrap

def serial(p,e):return p.d[e['offset']:e['offset']+e['size']]

def preserve(before,after,allowed):
    a=parsed(unwrap(before)[1]);b=parsed(unwrap(after)[1]);changed=[]
    assert a.d[36:52]==b.d[36:52] and len(a.exports)==len(b.exports)
    assert a.names==b.names[:len(a.names)] and a.imports==b.imports[:len(a.imports)]
    for x,y in zip(a.exports,b.exports):
        assert all(x[k]==y[k] for k in ('class_index','super_index','outer','name','flags'))
        if serial(a,x)!=serial(b,y):changed.append(a.resolve(x['index']))
        if x['class_index']==0:assert serial(a,x)==serial(b,y)
    assert set(changed)==allowed
    return dict(changed_functions=changed,unchanged_exports=len(a.exports)-len(changed),classes_preserved=True,guid_preserved=True)

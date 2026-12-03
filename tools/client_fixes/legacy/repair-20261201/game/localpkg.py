from pathlib import Path
import sys,json
W=Path(__file__).resolve().parent
sys.path[:0]=[str(W/'tools/PlayerLatency'),str(W/'tools/UE2')]
from bytecode import *
from script_tools import code
BASE=W.parents[2]/'原始凯旋原版客户端/EGClient/Bin'
ALL={}
for pack in ('Sephiroth','Engine','GuardStoneFx','EnchantFx','SpecialFx','TransFx'):
    raw=(BASE/(pack+'.spg')).read_bytes()
    plain=unwrap(raw)[1]; assert wrap(plain)==raw
    ALL[pack]=parsed(plain)
def show(pack,fn):
    p=ALL[pack];_,_,body,r=code(p,fn)
    roots=[];end=0
    for n in sorted(r.nodes,key=lambda x:x['start']):
        if n['start']>=end:
            roots.append((n['mem'],n['start'],hex(n['op']),body[n['start']:n['end']].hex()[:55],[(i['mem'],p.resolve(i['ref'])) for i in r.nodes if 'ref' in i and i['op'] in (0,1,0x13,0x1c) and n['start']<=i['start']<n['end']][:6]))
            end=n['end']
    print(fn,roots)
if __name__=='__main__':
    for pack,fn in [('Engine','PlayerController.Destroyed'),('EnchantFx','RingAttach.Tick'),('Sephiroth','ClientController.Pet_Destroy'),('Sephiroth','ClientController.SpawnStun'),('Sephiroth','ClientController.AddEnchant'),('Sephiroth','ClientCommandProcessor.ShootProjectile'),('SpecialFx','BASIC_Levelup.PostBeginPlay')]: show(pack,fn)

from pathlib import Path
from bytecode import compact

def update_text(p,api):
    text=p.exports[api.ref('ClientController.ScriptText')-1]
    serial=p.d[text['offset']:text['offset']+text['size']]
    assert serial[:9]==bytes(9)
    p.o=text['offset']+9
    count=p.compact()
    original=p.d[p.o:p.o+count-1]
    assert original.decode('utf-8').encode('utf-8')==original and serial.endswith(original+b'\0')
    before=original.decode('utf-8');newline='\r\n'
    def function(name):
        a=before.index('exec function '+name+'(')
        b=before.index(newline+'}',a)+len(newline)+1
        return before[a:b]
    old_add=function('AddEnchant');old_del=function('RemoveEnchant')
    add=old_add.split(newline)
    lines=[]
    for line in add:
        if line.strip()=='local EnchantType EnchantType;':
            lines.extend([line,'\tlocal int i, Count;'])
        elif '生成附魔对象并添加到玩家的附魔列表' in line:
            lines.extend('''		if (Character(Pawn) == None)
			return;
		for (i = 0; i < Character(Pawn).EnchantTypes.Length; i++)
		{
			EnchantType = Character(Pawn).EnchantTypes[i];
			if (EnchantType != None && EnchantType.Owner == Pawn && EnchantType.EnchantDesc ~= Name)
			{
				Count++;
				if (EnchantType.bDeleteMe)
					Count++;
				if (EnchantType.Class != EnchantClass)
					Count++;
			}
		}
		if (Count == 1)
			return;'''.splitlines())
            lines.append(line)
        elif line.strip()=='EnchantType = Spawn(EnchantClass, Pawn);':
            lines.extend([line,'\t\tif (EnchantType == None)','\t\t\treturn;'])
        elif line.strip()=='EnchantType.EnchantDesc = Name;':
            lines.extend([line,'\t\tRemoveEnchant(Name);'])
        else:lines.append(line)
    new_add=newline.join(lines)
    assert 'Count == 1' in new_add and 'RemoveEnchant(Name);' in new_add
    old_head, sep, body=old_del.partition('\t// 查找指定名称的附魔')
    assert sep
    body=(sep+body).removesuffix(newline+'}')
    assert body.count('EnchantType.Destroy();')==1 and body.count('Character(Pawn).EnchantTypes.Remove(i, 1);')==1
    body=body.replace('EnchantType.EnchantDesc == Name','EnchantType.EnchantDesc ~= Name')
    original_actions='\t\tEnchantType.Destroy();'+newline+'\t\tCharacter(Pawn).EnchantTypes.Remove(i, 1);'
    body=body.replace(original_actions,'\t\tCharacter(Pawn).EnchantTypes.Remove(i, 1);'+newline+'\t\tif (EnchantType.Owner == Pawn)'+newline+'\t\t\tEnchantType.Destroy();')
    new_del=old_head+'\twhile (true)'+newline+'\t{'+newline+newline.join('\t'+x if x else x for x in body.split(newline))+newline+'\t\telse'+newline+'\t\t\treturn;'+newline+'\t}'+newline+'}'
    after=before.replace(old_add,new_add,1).replace(old_del,new_del,1)
    assert after.replace(new_add,old_add,1).replace(new_del,old_del,1)==before
    new=after.encode('utf-8')
    api.changes.append((text,serial[:9]+compact(len(new)+1)+new+b'\0'))
    dest=Path(__file__).resolve().parent/'qa'
    (dest/'AddEnchant.uc').write_bytes(new_add.encode())
    (dest/'RemoveEnchant.uc').write_bytes(new_del.encode())

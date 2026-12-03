from pathlib import Path
import shutil,subprocess
here=Path(__file__).resolve().parent
root=here.parents[2]
old=root/'.bug-work/flight-fix-v38/cleanup/sdk/Bin'
out=here/'sdk/Bin'
def get(name):
 return next((root/'更新文件').glob('V3.13-*/Bin/'+name))

# Imported and local field names retain their original exporting package and owner.
GUARD="""    if (Character(Pawn) == None || Pawn.bDeleteMe || Pawn.Controller != Self)
        return;"""
NEW={
'ServerController':{'NetRecv_StartStun':GUARD+"""
    Character(Pawn).PlayAnimAction('Idle',1,0.1);"""},
'SephirothPlayer':{'ResetWaitingAttackResult':"""    if (PSI != None)
        PSI.nWaitingAttackResultCnt = 0;""",'NetRecv_PetInvenResize':"""    if (PSI == None || PSI.PetInventory == None)
        return;
    PSI.PetInventory.InvenWidth = Width;
    PSI.PetInventory.InvenHeight = Height;
    if (SephirothInterface(myHUD) != None && SephirothInterface(myHUD).PetBag != None)
        SephirothInterface(myHUD).PetBag.SetInvenSize(Width, Height);"""},
'messenger':{'OpenReceiveNoteInterface':"""    if (Num < 0 || Num >= SephirothPlayer(PlayerOwner).InBoxNotes.Length)
        return;
    if (SendNote != None)
        CloseSendNoteInterface();
    if (ReceiveNote != None)
        CloseReceiveNoteInterface();
    ReceiveNote = ReceiveNote(AddInterface("SephirothUI.ReceiveNote"));
    if (ReceiveNote != None)
    {
        ReceiveNote.ShowInterface();
        ReceiveNote.SetNoteNum(Num);
    }"""},
'ReceiveNote':{'SetNoteNum':"""    if (Num < 0 || Num >= SephirothPlayer(PlayerOwner).InBoxNotes.Length)
        return;
    NoteNum = Num;
    if (!SephirothPlayer(PlayerOwner).InBoxNotes[Num].bRead && SephirothPlayer(PlayerOwner).Net != None)
        SephirothPlayer(PlayerOwner).Net.NotiNoteInboxRead(SephirothPlayer(PlayerOwner).InBoxNotes[Num].NoteID);
    NextNoteNum = GetNextNonReadNoteNum();
    if (RichEdit != None)
    {
        RichEdit.bReadOnly = true;
        RichEdit.SetText(SephirothPlayer(PlayerOwner).InBoxNotes[Num].Body);
    }"""},
'ClientController':{'ReadNote':"""    local int i;
    for (i = 0; i < InBoxNotes.Length; i++)
    {
        if (InBoxNotes[i].NoteID == nID && !InBoxNotes[i].bRead)
        {
            InBoxNotes[i].bRead = true;
            if (InStr(InBoxNotes[i].From, "SYS@") == -1)
            {
                if (nNoteUnread > 0)
                    nNoteUnread--;
            }
            else if (nHelperUnread > 0)
                nHelperUnread--;
            break;
        }
    }"""}
}
if __name__=='__main__':
 out.mkdir(parents=True,exist_ok=True)
 for f in old.iterdir():
  if f.is_file() and (f.suffix.lower() in ('.dll','.exe','.ini','.int','.chn','.dat') or f.name=='Editor.u') and not (out/f.name).exists():shutil.copyfile(f,out/f.name)
 for f in old.glob('*.u'):
  shutil.copyfile(f,out/f.name) if not (out/f.name).exists() or (out/f.name).stat().st_size!=f.stat().st_size else None
 raw=(old/'FlightCompile.ini').read_bytes()
 enc='utf-16' if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else 'latin1'
 ini=raw.decode(enc).replace('EditPackages=FlightDepartureDonor','EditPackages=Interface\r\nEditPackages=SephirothUI\r\nEditPackages=V314Script')
 assert 'EditPackages=V314Script' in ini
 (out/'Fixed.ini').write_bytes(ini.encode(enc))
 outpkg=out/'V314Script.u';outpkg.unlink(missing_ok=True)
 proc=subprocess.run([str(out/'UCC.exe'),'Editor.MakeCommandlet','ini=Fixed.ini','-unattended'],cwd=out,timeout=70,capture_output=True)
 log=(out/'UCC.log').read_bytes();(here/'compile.log').write_bytes(log)
 print(proc.returncode,log.decode('cp936','replace')[-3000:]);assert proc.returncode==0 and outpkg.is_file()

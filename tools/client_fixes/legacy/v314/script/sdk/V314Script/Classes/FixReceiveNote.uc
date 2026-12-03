class FixReceiveNote extends ReceiveNote;
function SetNoteNum(int Num)
{
    if (Num < 0 || Num >= SephirothPlayer(PlayerOwner).InBoxNotes.Length)
        return;
    NoteNum = Num;
    if (!SephirothPlayer(PlayerOwner).InBoxNotes[Num].bRead && SephirothPlayer(PlayerOwner).Net != None)
        SephirothPlayer(PlayerOwner).Net.NotiNoteInboxRead(SephirothPlayer(PlayerOwner).InBoxNotes[Num].NoteID);
    NextNoteNum = GetNextNonReadNoteNum();
    if (RichEdit != None)
    {
        RichEdit.bReadOnly = true;
        RichEdit.SetText(SephirothPlayer(PlayerOwner).InBoxNotes[Num].Body);
    }
}

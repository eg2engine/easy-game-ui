class Fixmessenger extends messenger;
function OpenReceiveNoteInterface(int Num)
{
    if (Num < 0 || Num >= SephirothPlayer(PlayerOwner).InBoxNotes.Length)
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
    }
}

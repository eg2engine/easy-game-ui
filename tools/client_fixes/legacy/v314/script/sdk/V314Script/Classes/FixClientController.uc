class FixClientController extends ClientController;
event ReadNote(int nID)
{
    local int i;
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
    }
}

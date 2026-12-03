class FixSephirothPlayer extends SephirothPlayer;
event ResetWaitingAttackResult()
{
    if (PSI != None)
        PSI.nWaitingAttackResultCnt = 0;
}

event NetRecv_PetInvenResize(int Width, int Height)
{
    if (PSI == None || PSI.PetInventory == None)
        return;
    PSI.PetInventory.InvenWidth = Width;
    PSI.PetInventory.InvenHeight = Height;
    if (SephirothInterface(myHUD) != None && SephirothInterface(myHUD).PetBag != None)
        SephirothInterface(myHUD).PetBag.SetInvenSize(Width, Height);
}

class SpiritReleaseEffect extends SpiritType;
event Destroyed()
{
    local SpiritReleaseReceiver Holder;
    foreach AllObjects(class'SpiritReleaseReceiver', Holder)
    {
        if (Holder.Level != None && !Holder.bDeleteMe && Holder.ReleaseSpiritReference(Self))
            break;
    }
    Super.Destroyed();
}

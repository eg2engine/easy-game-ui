class SpiritReleasePlayer extends NephilimPlayer;
function bool ReleaseSpiritReference(Actor ReleasedSpirit)
{
    if (SpiritType != ReleasedSpirit)
        return false;
    SpiritType = None;
    return true;
}

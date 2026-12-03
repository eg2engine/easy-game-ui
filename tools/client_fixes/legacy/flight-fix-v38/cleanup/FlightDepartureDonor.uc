class FlightDepartureDonor extends Character;

event Destroyed()
{
    local EffectProjectile P;

    Super(Pawn).Destroyed();
    foreach AllObjects(class'EffectProjectile', P)
    {
        if (P.Level != None && !P.bDeleteMe &&
            (P.TargetActor == Self || P.Shooter == Self || P.Instigator == Self))
        {
            P.ProcessDanglings(Self);
        }
    }
    if (HaloEffect != None)
        HaloEffect.Destroy();
    HaloEffect = None;
}

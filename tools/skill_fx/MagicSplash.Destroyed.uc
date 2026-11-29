event Destroyed()
{
    // Keep the original two explicit references, then catch partial-spawn and
    // subclass-array omissions by following the actual Owner relationship.
    if (Drop != None)
        Drop.Destroy();
    if (Explosion != None)
        Explosion.Destroy();
    foreach ChildActors(class'Actor', Drop)
    {
        if (Drop != None && Drop != Self && Drop.Owner == Self && !Drop.bDeleteMe)
            Drop.Destroy();
    }
    Drop = None;
    Explosion = None;
    Super.Destroyed();
}

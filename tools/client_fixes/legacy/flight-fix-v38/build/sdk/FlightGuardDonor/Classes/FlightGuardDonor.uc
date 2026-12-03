class FlightGuardDonor extends ClientController;

function Actor SpawnFireEffect(Skill Skill, Actor TargetActor, vector TargetLocation, optional int Sequence)
{
    local class<Actor> FireClass;
    local Actor Shot;
    local vector BoneLocation;
    local rotator AimRotation;
    local int i;
    local float rot;
    local LevelInfo CandidateLevel;

    if (TargetActor != None)
    {
        i = 0;
        foreach AllActors(class'Actor', Shot)
        {
            if (Shot == TargetActor)
            {
                i = 1;
                break;
            }
        }
        if (i == 0 && Pawn != None)
        {
            foreach Pawn.AllActors(class'Actor', Shot)
            {
                if (Shot == TargetActor)
                {
                    i = 1;
                    break;
                }
            }
        }
        if (i == 0)
        {
            foreach AllObjects(class'LevelInfo', CandidateLevel)
            {
                if (CandidateLevel.Game != None &&
                    ((GameManager(Level.Game) != None && CandidateLevel.Game == Level.Game) ||
                     (Pawn != None && Pawn.Level != None && GameManager(Pawn.Level.Game) != None && CandidateLevel.Game == Pawn.Level.Game)))
                {
                    foreach CandidateLevel.AllActors(class'Actor', Shot)
                    {
                        if (Shot == TargetActor)
                        {
                            i = 1;
                            break;
                        }
                    }
                    if (i != 0)
                        break;
                }
            }
        }
        if (i == 0)
            TargetActor = None;
        Shot = None;
        CandidateLevel = None;
    }
    return None;
}

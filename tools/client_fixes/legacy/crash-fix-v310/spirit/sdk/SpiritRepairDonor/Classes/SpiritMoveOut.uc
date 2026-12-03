class SpiritMoveOut extends SephirothPlayer;
event NetRecv_ActorOut(ServerInfo SI, Actor Actor)
{
    local NephilimPlayer CC;
    local SephirothInterface Interface;
    local SephirothController Controller;
    local Hero HeroActor;
    local Pawn PawnActor;
    local SpiritType LiveSpirit;
    local LevelInfo SpiritLevel;
    local bool bFoundSpirit;

    if (CC.SpiritType != None)
    {
        foreach HeroActor.AllActors(class'SpiritType', LiveSpirit)
        {
            if (LiveSpirit == CC.SpiritType && LiveSpirit.Owner == HeroActor)
            {
                bFoundSpirit = True;
                break;
            }
        }
        if (!bFoundSpirit && CC.Level != HeroActor.Level)
        {
            foreach CC.AllActors(class'SpiritType', LiveSpirit)
            {
                if (LiveSpirit == CC.SpiritType && LiveSpirit.Owner == HeroActor)
                {
                    bFoundSpirit = True;
                    break;
                }
            }
        }
        if (!bFoundSpirit)
        {
            foreach AllObjects(class'LevelInfo', SpiritLevel)
            {
                if (SpiritLevel != HeroActor.Level && SpiritLevel != CC.Level && SpiritLevel.Game != None
                    && ((HeroActor.Level != None && SpiritLevel.Game == HeroActor.Level.Game)
                        || (CC.Level != None && SpiritLevel.Game == CC.Level.Game)
                        || (Level != None && SpiritLevel.Game == Level.Game)))
                {
                    foreach SpiritLevel.AllActors(class'SpiritType', LiveSpirit)
                    {
                        if (LiveSpirit == CC.SpiritType && LiveSpirit.Owner == HeroActor)
                        {
                            bFoundSpirit = True;
                            break;
                        }
                    }
                    if (bFoundSpirit)
                        break;
                }
            }
        }
        if (bFoundSpirit)
        {
            if (LiveSpirit.AnimHost == Actor)
                LiveSpirit.AnimHost = None;
        }
        else
            CC.SpiritType = None;
    }
}

class CorpseDonor extends Character;

function RegisterCorpse()
{
    local ModelServerInfo DepartingInfo;
    if (ServerController(Controller) != None && Controller.Pawn == Self)
    {
        DepartingInfo = ServerController(Controller).MSI;
        if (DepartingInfo != None && (DepartingInfo.bDeleteMe || DepartingInfo.Owner != Controller))
            DepartingInfo = None;
        Controller.Pawn = None;
    }
    UnPossessed();
    if (DepartingInfo != None && !DepartingInfo.bDeleteMe && Owner == None && Controller == None)
        SetOwner(DepartingInfo);
}

function RetireCorpse()
{
    local GameManager RosterGame;
    local ClientController LocalClient;
    local ModelServerInfo DepartingInfo;
    local int CreatureIndex;

    if (IsA('Creature') && Level != None)
    {
        RosterGame = GameManager(Level.Game);
        if (RosterGame != None)
        {
            for (CreatureIndex = RosterGame.Creatures.Length - 1; CreatureIndex >= 0; CreatureIndex--)
                if (RosterGame.Creatures[CreatureIndex] == Self)
                    RosterGame.Creatures.Remove(CreatureIndex, 1);
            LocalClient = RosterGame.PlayerOwner;
            DepartingInfo = ModelServerInfo(Owner);
            if (DepartingInfo != None && Controller == None && Owner == DepartingInfo)
                SetOwner(None);
            else
                DepartingInfo = None;
            if (LocalClient != None && !LocalClient.bDeleteMe)
            {
                if (DepartingInfo != None && !DepartingInfo.bDeleteMe && !bDeleteMe)
                    LocalClient.NetRecv_ActorOut(DepartingInfo, Self);
                if (LocalClient.AimActor == Self)
                    LocalClient.SelectActor(None);
                if (LocalClient.LastHitEnemy == Self)
                    LocalClient.LastHitEnemy = None;
                if (LocalClient.LockedTarget == Self)
                    LocalClient.LockedTarget = None;
                if (LocalClient.SecondSkillTarget == Self)
                    LocalClient.SecondSkillTarget = None;
                if (LocalClient.Hit.Actor == Self)
                    LocalClient.Hit.Actor = None;
            }

        }
    }
}

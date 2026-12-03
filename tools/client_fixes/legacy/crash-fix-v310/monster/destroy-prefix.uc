	local EffectProjectile P;
	local Controller BoundServerController;

	if (IsA('Creature'))
	{
		if (Controller == None && bIsDead)
			goto CreatureControllersCleared;
		if (Level != None)
		{
			for (BoundServerController = Level.ControllerList; BoundServerController != None; BoundServerController = BoundServerController.NextController)
			{
				if (ServerController(BoundServerController) != None)
				{
					if (BoundServerController.Pawn == Self) BoundServerController.Pawn = None;
					if (Controller == BoundServerController)
					{
						Controller = None;
						goto CreatureControllersCleared;
					}
				}
			}
		}
		foreach AllObjects(class'ServerController', BoundServerController)
		{
			if (BoundServerController.Pawn == Self) BoundServerController.Pawn = None;
			if (Controller == BoundServerController) Controller = None;
		}
	}
CreatureControllersCleared:
	Super.Destroyed();

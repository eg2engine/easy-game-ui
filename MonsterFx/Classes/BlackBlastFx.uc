class BlackBlastFx extends MagicSplash;

var StaticMeshActor LoopMesh[2];


event SetRadius(int Radius)
{
	local vector SpawnLoc;
	local actor HitActor;
	local Actor LocalCast, LocalExplo, LocalLoop;
	local vector HitLocation, HitNormal;
	local vector Start, End;
	local float EmitOffset;

	local StaticMesh smLoop;

	Start = Location;
	End = Start;
	End.Z -= 1000;
	HitActor = Trace(HitLocation, HitNormal, End, Start, true);

	if ( DropClass != None && ExplosionClass != None )
	{
		SpawnLoc = Location;

		if ( HitActor != None && (HitActor.bWorldGeometry || HitActor.IsA('TerrainInfo') || HitActor.IsA('StaticMeshActor')))
		{
			EmitOffset = Location.Z - HitLocation.Z;
			SpawnLoc.Z += -1 * (EmitOffset - CollisionHeight/2);
		}

		if ( DropClass != None )
			Drop = Spawn(DropClass, Self, , SpawnLoc);

		if ( ExplosionClass != None )
			Explosion = Spawn(ExplosionClass, Self, , SpawnLoc);

		if ( LoopMesh[0] == None )
			LoopMesh[0] = Spawn(class'StaticMeshActor', Self, , SpawnLoc);

		if ( LoopMesh[0] != None )
		{
			smLoop = StaticMesh(DynamicLoadObject("JEF_BlackBlade_ST.M_BlackBlade_Loop1", class'StaticMesh'));

			if ( smLoop != None )
				LoopMesh[0].SetStaticMesh(smLoop);
		}

		if ( LoopMesh[1] == None )
			LoopMesh[1] = Spawn(class'StaticMeshActor', Self, , SpawnLoc);

		if ( LoopMesh[1] != None )
		{
			smLoop = StaticMesh(DynamicLoadObject("JEF_BlackBlade_ST.M_BlackBlade_Loop2", class'StaticMesh'));

			if ( smLoop != None )
				LoopMesh[1].SetStaticMesh(smLoop);
		}
	}
}


event Destroyed()
{
	Super.Destroyed();

	if ( LoopMesh[0] != None )
	{
		LoopMesh[0].Destroy();
		LoopMesh[0] = None;
	}

	if ( LoopMesh[1] != None )
	{
		LoopMesh[1].Destroy();
		LoopMesh[1] = None;
	}
}

defaultproperties
{
     DropClass=Class'MonsterFx.BlackBlast_Explosion'
     ExplosionClass=Class'MonsterFx.BlackBlast_Loop'
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     LifeSpan=31.100000
}

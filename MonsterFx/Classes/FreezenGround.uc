class FreezenGround extends MagicSplash;


var int DropCount;
var array<Actor> Drops;


event SetRadius(int Radius)
{
	local int i;
	local vector SpawnLoc;
	local Actor LocalDrop;
	local vector HitLocation, HitNormal;
	local actor HitActor;
	local vector Start, End;
	local float EmitOffset;
	local float fRadius;

	fRadius = Radius;
	Start = Location;
	End = Start;
	End.Z -= 1000;
	HitActor = Trace(HitLocation, HitNormal, End, Start, true);

	if (DropClass != None)
	{
		SpawnLoc = Location;
		for(i=0; i < DropCount; i++)
		{
			if (HitActor != None && (HitActor.bWorldGeometry || HitActor.IsA('TerrainInfo') || HitActor.IsA('StaticMeshActor')))
			{
				EmitOffset = Location.Z - HitLocation.Z;
				SpawnLoc.Z += -1 * (EmitOffset - CollisionHeight/2);
			}
			LocalDrop = Spawn(DropClass,Self,,SpawnLoc);

			if (LocalDrop != None && !LocalDrop.bDeleteMe)
			{
				Projector(LocalDrop).DetachProjector(true);
				Projector(LocalDrop).FOV *= fRadius/450;
				Projector(LocalDrop).AttachProjector();
				Drops[Drops.Length] = LocalDrop;
			}
		}
	}
}

event Destroyed()
{
	local int i;

	for (i=0;i<Drops.Length;i++)
	{
		if (Drops[i] != None)
		{
			Drops[i].Destroy();
			Drops[i] = None;
		}
	}

	Drops.Remove(0,Drops.Length);

	Super.Destroyed();
}

event LostChild(Actor Child)
{
	local int i;
	for (i=0;i<Drops.Length;i++)
	{
		if (Drops[i] != None && Child == Drops[i])
		{
			Drops[i] = None;
			return;
		}
	}
}

defaultproperties
{
     DropCount=1
     DropClass=Class'TransFx.BlueDecal_Drop'
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     LifeSpan=10.000000
}

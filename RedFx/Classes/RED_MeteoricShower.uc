class RED_MeteoricShower extends MagicSplash;

var int DropCount;
var array<Actor> Drops;

event SetRadius(int Radius)
{
	local int i;
	local vector SpawnLoc;

	if (DropClass != None)
	{
		for (i = 0;i < DropCount;i++)
		{
			SpawnLoc = Location;
			Drop = Spawn(DropClass,Self,,SpawnLoc);
			if (Drop != None && !Drop.bDeleteMe)
			{
				Drops[Drops.Length] = Drop;
				Emitter(Drop).Emitters[0].StartLocationRange.X.Min = -Radius;
				Emitter(Drop).Emitters[0].StartLocationRange.X.Max = Radius;
				Emitter(Drop).Emitters[0].StartLocationRange.Y.Min = -Radius;
				Emitter(Drop).Emitters[0].StartLocationRange.Y.Max = Radius;
				Emitter(Drop).Emitters[1].StartLocationRange.X.Min = -Radius;
				Emitter(Drop).Emitters[1].StartLocationRange.X.Max = Radius;
				Emitter(Drop).Emitters[1].StartLocationRange.Y.Min = -Radius;
				Emitter(Drop).Emitters[1].StartLocationRange.Y.Max = Radius;
				Emitter(Drop).Emitters[2].StartLocationRange.X.Min = -Radius;
				Emitter(Drop).Emitters[2].StartLocationRange.X.Max = Radius;
				Emitter(Drop).Emitters[2].StartLocationRange.Y.Min = -Radius;
				Emitter(Drop).Emitters[2].StartLocationRange.Y.Max = Radius;
			}
		}
	}

}


event Destroyed()
{
	local int i;
	for (i=0;i<Drops.Length;i++)
	{
		if (Drops[i] != None) {
			Drops[i].Destroy();
			Drops[i] = None;
		}
	}
	Drops.Remove(0,Drops.Length);

	Drop = None;
	Explosion = None;

	Super.Destroyed();
}

event LostChild(Actor Child)
{
	local int i;
	for (i=0;i<Drops.Length;i++) {
		if (Drops[i] != None && Child == Drops[i]) {
			Drops[i] = None;
			return;
		}
	}
}

defaultproperties
{
     DropCount=1
     DropClass=Class'RedFx.RED_MeteoricShower_Drop'
     SpawnSoundString="RedSound.Meteoric_Explosion"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     LifeSpan=10.000000
}

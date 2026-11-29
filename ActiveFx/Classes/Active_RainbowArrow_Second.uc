class Active_RainbowArrow_Second extends MagicSplash;



var int DropCount;
var array<Actor> Drops;
var array<Actor> Explos;



event SetRadius(int Radius)
{
	local int    i;
	local Actor  LocalDrop;
	local Actor  Explo;

	if (DropClass != None && ExplosionClass != None) {
		for (i = 0;i < DropCount;i++) {
			LocalDrop = Spawn(DropClass,Self);
			Explo = Spawn(ExplosionClass, Self);
			if ((LocalDrop != None && !LocalDrop.bDeleteMe)&&(Explo != None && !Explo.bDeleteMe) ) {
				Drops[Drops.Length] = LocalDrop;
				Explos[Explos.Length] = Explo;
				Emitter(LocalDrop).Emitters[0].StartLocationRange.X.Min = -Radius;
				Emitter(LocalDrop).Emitters[0].StartLocationRange.X.Max = Radius;
				Emitter(LocalDrop).Emitters[0].StartLocationRange.Y.Min = -Radius;
				Emitter(LocalDrop).Emitters[0].StartLocationRange.Y.Max = Radius;
				Emitter(Explo).Emitters[0].StartLocationRange.X.Min = -Radius;
				Emitter(Explo).Emitters[0].StartLocationRange.X.Max = Radius;
				Emitter(Explo).Emitters[0].StartLocationRange.Y.Min = -Radius;
				Emitter(Explo).Emitters[0].StartLocationRange.Y.Max = Radius;
			}
		}
	}
}


event Destroyed()
{
	local int i, j;

	for (i=0;i<Drops.Length;i++) {
		if (Drops[i] != None) {
			Drops[i].Destroy();
			Drops[i] = None;
		}
	}
	for (j=0;j<Explos.Length;j++) {
		if (Explos[j] != None) {
			Explos[j].Destroy();
			Explos[j] = None;
		}
	}

	Drops.Remove(0,Drops.Length);
	Explos.Remove(0,Explos.Length);
	Super.Destroyed();
}

event LostChild(Actor Child)
{
	local int i, k;
	for (i=0;i<Drops.Length;i++) {
		if (Drops[i] != None && Child == Drops[i]) {
			Drops[i] = None;
			return;
		}
	}
	for (k=0;k<Explos.Length;k++) {
		if (Explos[k] != None && Child == Explos[k]) {
			Explos[k] = None;
			return;
		}
	}
}

defaultproperties
{
     DropCount=1
     DropClass=Class'ActiveFx.Active_RainbowArrow_Drop'
     ExplosionClass=Class'ActiveFx.Active_RainbowArrow_SecondExplo'
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     LifeSpan=10.000000
}

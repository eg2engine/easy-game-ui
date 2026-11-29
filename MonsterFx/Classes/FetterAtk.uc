class FetterAtk extends MagicSplash;

var int DropCount;
var array<Actor> Drops;
var array<Actor> Explos;


event SetRadius(int Radius)
{
	local int i;
	local vector SpawnLoc;
	local Actor LocalDrop;
	local Actor Explo;
	local vector HitLocation, HitNormal;
	local actor HitActor;
	local vector Start, End;
	local float EmitOffset;
	local float fRadius;

	fRadius = Radius / 1.6f;
	Start = Location;
	End = Start;
	End.Z -= 1000;
	HitActor = Trace(HitLocation, HitNormal, End, Start, true);

	if (DropClass != None && ExplosionClass != None) {
		SpawnLoc = Location;
		for (i = 0;i < DropCount;i++) {
			if (HitActor != None && (HitActor.bWorldGeometry || HitActor.IsA('TerrainInfo') || HitActor.IsA('StaticMeshActor'))) {
				EmitOffset = Location.Z - HitLocation.Z;
				SpawnLoc.Z += -1 * (EmitOffset - CollisionHeight/2);
			}
			LocalDrop = Spawn(DropClass,Self,,SpawnLoc);
			Explo = Spawn(ExplosionClass,Self,,SpawnLoc);
			if (LocalDrop != None && !LocalDrop.bDeleteMe) {
				Emitter(Explo).Emitters[0].StartSizeRange.X.Min *= Radius/300;
				Emitter(Explo).Emitters[0].StartSizeRange.X.Max *= Radius/300;
				Projector(LocalDrop).DetachProjector(true);
				Projector(LocalDrop).FOV *= fRadius/300;
				Projector(LocalDrop).AttachProjector();
				Drops[Drops.Length] = LocalDrop;
				Explos[Explos.Length] = Explo;
			}
		}
	}
}

event Destroyed()
{
	local int i;

	for (i=0;i<Drops.Length;i++) {
		if (Drops[i] != None) {
			Drops[i].Destroy();
			Drops[i] = None;
		}
	}

	for (i=0;i<Explos.Length;i++) {
		if (Explos[i] != None) {
			Explos[i].Destroy();
			Explos[i] = None;
		}
	}
	Drops.Remove(0,Drops.Length);
	Explos.Remove(0,Explos.Length);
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
	for (i=0;i<Explos.Length;i++) {
		if (Explos[i] != None && Child == Explos[i]) {
			Explos[i] = None;
			return;
		}
	}
}

defaultproperties
{
     DropCount=1
     DropClass=Class'MonsterFx.FetterAtk_Drop'
     ExplosionClass=Class'MonsterFx.FetterAtk_Explo'
     SpawnSoundString="Transformation.WinterRestriction"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     LifeSpan=10.000000
}

class ThunderBoltFx extends MagicSplash;

var int DropCount;
var array<Actor> Explos;

event SetRadius(int Radius)
{
	local int i;
	local vector SpawnLoc;
	local Actor LocalDrop;
	local vector HitLocation, HitNormal;
	local actor HitActor;
	local vector Start, End;
	local float EmitOffset;

	Start = Location;
	End = Start;
	End.Z -= 1000;
	HitActor = Trace(HitLocation, HitNormal, End, Start, true);
	if (ExplosionClass != None) {
		SpawnLoc = Location;
		for (i = 0;i < DropCount;i++) {
			if (HitActor != None && (HitActor.bWorldGeometry || HitActor.IsA('TerrainInfo') || HitActor.IsA('StaticMeshActor'))) {
				EmitOffset = Location.Z - HitLocation.Z;
				SpawnLoc.Z += -1 * (EmitOffset - CollisionHeight/2);
			}
			LocalDrop = Spawn(ExplosionClass,Self,,SpawnLoc);
			if (LocalDrop != None && !LocalDrop.bDeleteMe) {
				Explos[Explos.Length] = LocalDrop;
			}
		}
	}
}

defaultproperties
{
     DropCount=1
     ExplosionClass=Class'MonsterFx.ThunderBolt_Drop'
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     LifeSpan=10.000000
}

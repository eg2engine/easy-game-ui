class RED_FireRain extends MagicSplash;

event Destroyed()
{
	if (Drop != None)
		Drop.Destroy();
	if (Explosion != None)
		Explosion.Destroy();
	Super.Destroyed();
}

defaultproperties
{
     DropClass=Class'RedFx.RED_FireRain_Drop'
     ExplosionClass=Class'RedFx.RED_FireRain_Explosion'
     SpawnSoundString="RedSound.FireRain_Explosion"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     LifeSpan=10.000000
}

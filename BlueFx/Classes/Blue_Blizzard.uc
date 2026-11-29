class Blue_Blizzard extends MagicSplash;

defaultproperties
{
     DropClass=Class'BlueFx.Blue_Blizzard_Drop'
     ExplosionClass=Class'BlueFx.Blue_Blizzard_Explosion'
     SpawnSoundString="BlueSound.Blizzard_Projectile"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     LifeSpan=10.000000
}

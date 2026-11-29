class Riot_Casting extends SepEmitter;

function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 7, false, 128, 1, false);
}

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter25
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.300000,RelativeSize=50.000000)
         StartSizeRange=(X=(Min=2.000000,Max=2.000000))
         InitialParticlesPerSecond=20.000000
         Texture=Texture'ActiveSkill_T.RainHitRing'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(0)=SpriteEmitter'ActiveFx.Riot_Casting.SpriteEmitter25'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter26
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.200000,RelativeSize=100.000000)
         StartSizeRange=(X=(Min=3.000000,Max=3.000000))
         InitialParticlesPerSecond=20.000000
         Texture=Texture'ActiveSkill_T.RainbowCast_a00'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(1)=SpriteEmitter'ActiveFx.Riot_Casting.SpriteEmitter26'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter27
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.300000,RelativeSize=100.000000)
         StartSizeRange=(X=(Min=2.000000,Max=2.000000))
         InitialParticlesPerSecond=20.000000
         Texture=FireTexture'ActiveSkill_T.ShockWave_Spark1'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(2)=SpriteEmitter'ActiveFx.Riot_Casting.SpriteEmitter27'

     bLightChanged=True
     bNoDelete=False
     Region=(ZoneNumber=1)
     Tag="Riot_Casting"
     Location=(X=-127.545242,Y=-631.941772)
     SpawnSoundString="ActiveSound.Riot_Casting"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

class ReflectHits extends SepEmitter;


function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 5, false, 128, 1, false);
}

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter271
         UseColorScale=True
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         DampRotation=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=-10.000000)
         ColorScale(0)=(Color=(B=151,G=187,R=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=61,G=118,R=197))
         ColorScaleRepeats=1.000000
         MaxParticles=15
         AutoResetTimeRange=(Min=0.500000,Max=0.600000)
         StartLocationRange=(X=(Min=-80.000000,Max=80.000000),Y=(Min=-100.000000,Max=100.000000),Z=(Min=-50.000000,Max=100.000000))
         SpinsPerSecondRange=(X=(Min=0.500000,Max=1.000000))
         RotationNormal=(X=1.000000)
         SizeScale(0)=(RelativeTime=0.010000,RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.500000,RelativeSize=5.000000)
         StartSizeRange=(X=(Min=30.000000,Max=10.000000),Y=(Min=50.000000,Max=50.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'ActiveSkill_T.Shockwave4V'
         LifetimeRange=(Min=0.500000,Max=0.800000)
     End Object
     Emitters(0)=SpriteEmitter'MonsterFx.ReflectHits.SpriteEmitter271'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter281
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255))
         ColorScale(1)=(RelativeTime=0.500000,Color=(B=145,G=145,R=238))
         MaxParticles=15
         StartLocationRange=(X=(Min=-80.000000,Max=80.000000),Y=(Min=-100.000000,Max=100.000000),Z=(Min=-50.000000,Max=100.000000))
         SizeScale(0)=(RelativeTime=0.100000,RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=10.000000)
         StartSizeRange=(X=(Min=90.000000,Max=50.000000),Y=(Min=90.000000,Max=50.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'NepDungeon_T.Skull02'
         LifetimeRange=(Min=0.500000,Max=1.000000)
     End Object
     Emitters(1)=SpriteEmitter'MonsterFx.ReflectHits.SpriteEmitter281'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter291
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255))
         ColorScale(1)=(RelativeTime=0.500000,Color=(B=145,G=145,R=238))
         MaxParticles=15
         StartLocationRange=(X=(Min=-80.000000,Max=80.000000),Y=(Min=-100.000000,Max=100.000000),Z=(Min=-50.000000,Max=100.000000))
         SizeScale(0)=(RelativeTime=0.100000,RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=10.000000)
         StartSizeRange=(X=(Min=90.000000,Max=50.000000),Y=(Min=90.000000,Max=50.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'NepDungeon_T.Skull02'
         LifetimeRange=(Min=0.500000,Max=1.000000)
     End Object
     Emitters(2)=SpriteEmitter'MonsterFx.ReflectHits.SpriteEmitter291'

     bLightChanged=True
     bNoDelete=False
     Region=(iLeaf=1,ZoneNumber=1)
     Location=(X=-395.276703,Y=-438.042603,Z=-31.073191)
     bSelected=True
     SpawnSoundString="ActiveSound.Nightmare_Explosion"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

class Eradication_Casting extends SepEmitter;

function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 6, false, 128, 1, false);
}

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter29
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=20.000000)
         MaxParticles=1
         StartLocationOffset=(Z=-60.000000)
         StartSpinRange=(X=(Min=32768.000000,Max=32768.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=5.000000,RelativeSize=12.000000)
         StartSizeRange=(X=(Min=70.000000,Max=70.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_AlphaBlend
         Texture=Texture'ActiveSkill_T.NovaT18'
     End Object
     Emitters(0)=SpriteEmitter'ActiveFx.Eradication_Casting.SpriteEmitter29'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter30
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(Z=-90.000000)
         StartLocationShape=PTLS_Sphere
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.500000,RelativeSize=2.000000)
         SizeScale(2)=(RelativeTime=1.000000,RelativeSize=1.000000)
         StartSizeRange=(X=(Min=80.000000,Max=80.000000))
         InitialParticlesPerSecond=20.000000
         Texture=Texture'NepArrow_T.LockDownG1'
         LifetimeRange=(Min=5.000000,Max=5.000000)
         StartVelocityRange=(Z=(Min=40.000000,Max=40.000000))
     End Object
     Emitters(1)=SpriteEmitter'ActiveFx.Eradication_Casting.SpriteEmitter30'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter32
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=5.000000)
         StartLocationOffset=(Z=-90.000000)
         StartLocationRange=(X=(Min=-50.000000,Max=50.000000),Y=(Min=-50.000000,Max=50.000000))
         SpinsPerSecondRange=(X=(Max=1.000000))
         StartSizeRange=(X=(Min=15.000000,Max=15.000000))
         InitialParticlesPerSecond=20.000000
         Texture=Texture'Effect_T.Basic.DeadSphere'
         LifetimeRange=(Min=5.000000,Max=5.000000)
         StartVelocityRange=(X=(Min=-20.000000,Max=20.000000),Y=(Min=-20.000000,Max=20.000000),Z=(Max=50.000000))
     End Object
     Emitters(2)=SpriteEmitter'ActiveFx.Eradication_Casting.SpriteEmitter32'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter33
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=4
         StartLocationOffset=(Z=-100.000000)
         StartLocationRange=(X=(Min=-80.000000,Max=80.000000),Y=(Min=-80.000000,Max=80.000000),Z=(Min=-10.000000,Max=10.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.050000,RelativeSize=1.100000)
         SizeScaleRepeats=10.000000
         StartSizeRange=(X=(Min=50.000000,Max=70.000000))
         InitialParticlesPerSecond=20.000000
         Texture=Texture'Effect_T.Basic.PotionCastG'
         LifetimeRange=(Min=5.000000,Max=5.000000)
         StartVelocityRange=(X=(Min=-5.000000,Max=5.000000),Y=(Min=-5.000000,Max=5.000000),Z=(Min=3.000000,Max=25.000000))
     End Object
     Emitters(3)=SpriteEmitter'ActiveFx.Eradication_Casting.SpriteEmitter33'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter34
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=3
         StartLocationOffset=(Z=-100.000000)
         StartLocationRange=(X=(Min=-50.000000,Max=50.000000),Y=(Min=-50.000000,Max=50.000000))
         InitialParticlesPerSecond=20.000000
         Texture=Texture'NepArrow_T.BoreShotG1'
         StartVelocityRange=(X=(Min=-20.000000,Max=20.000000),Y=(Min=-20.000000,Max=20.000000),Z=(Min=1.000000,Max=5.000000))
     End Object
     Emitters(4)=SpriteEmitter'ActiveFx.Eradication_Casting.SpriteEmitter34'

     bLightChanged=True
     bNoDelete=False
     Region=(iLeaf=2,ZoneNumber=1)
     Tag="Eradication_Casting"
     Location=(X=-1.780764,Y=-404.507904,Z=-33.891140)
     bSelected=True
     SpawnSoundString="ActiveSound.Eradication"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

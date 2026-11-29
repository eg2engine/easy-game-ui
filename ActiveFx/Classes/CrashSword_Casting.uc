class CrashSword_Casting extends SepEmitter;

function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 5, false, 128, 1, false);
}

defaultproperties
{
     Begin Object Class=MeshEmitter Name=MeshEmitter30
         StaticMesh=StaticMesh'Potion_M.PotionY1_02'
         UseParticleColor=True
         UseColorScale=True
         FadeOut=True
         RespawnDeadParticles=False
         SpinParticles=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=11,G=213,R=255))
         ColorScale(1)=(Color=(B=104,G=236,R=255))
         FadeOutStartTime=0.200000
         MaxParticles=1
         StartLocationOffset=(Z=-180.000000)
         SpinCCWorCW=(X=1.000000,Y=1.000000,Z=1.000000)
         StartSpinRange=(X=(Min=-90.000000,Max=90.000000))
         StartSizeRange=(Z=(Min=1.500000,Max=1.500000))
         InitialParticlesPerSecond=20.000000
         Texture=None
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(0)=MeshEmitter'ActiveFx.CrashSword_Casting.MeshEmitter30'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter45
         UseDirectionAs=PTDU_Up
         FadeOut=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseRegularSizeScale=False
         AutomaticInitialSpawning=False
         FadeOutStartTime=0.500000
         MaxParticles=3
         StartSpinRange=(X=(Min=32768.000000,Max=32768.000000))
         SizeScale(1)=(RelativeTime=0.050000,RelativeSize=2.000000)
         SizeScale(2)=(RelativeTime=1.000000,RelativeSize=2.100000)
         StartSizeRange=(X=(Min=150.000000,Max=150.000000),Y=(Min=200.000000,Max=250.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'Effect_T.RedMagic.Casting_C3'
         LifetimeRange=(Min=1.000000,Max=1.000000)
         StartVelocityRange=(X=(Min=-1.000000,Max=1.000000),Y=(Min=-1.000000,Max=1.000000),Z=(Max=100.000000))
     End Object
     Emitters(1)=SpriteEmitter'ActiveFx.CrashSword_Casting.SpriteEmitter45'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter46
         FadeOut=True
         RespawnDeadParticles=False
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=500.000000)
         FadeOutStartTime=0.300000
         MaxParticles=20
         StartLocationRange=(X=(Min=-80.000000,Max=80.000000),Y=(Min=-80.000000,Max=80.000000))
         StartSizeRange=(X=(Min=10.000000,Max=30.000000))
         InitialParticlesPerSecond=30.000000
         Texture=Texture'Potion_T.PotionY2_01'
         LifetimeRange=(Min=1.000000,Max=1.000000)
         StartVelocityRange=(Z=(Min=500.000000,Max=600.000000))
         VelocityLossRange=(Z=(Min=4.000000,Max=5.000000))
     End Object
     Emitters(2)=SpriteEmitter'ActiveFx.CrashSword_Casting.SpriteEmitter46'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter47
         UseDirectionAs=PTDU_Normal
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         FadeOutStartTime=0.200000
         MaxParticles=1
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=1.500000)
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'Potion_T.PotionY2_08'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(3)=SpriteEmitter'ActiveFx.CrashSword_Casting.SpriteEmitter47'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter48
         UseDirectionAs=PTDU_Up
         FadeOut=True
         RespawnDeadParticles=False
         UseRegularSizeScale=False
         AutomaticInitialSpawning=False
         FadeOutStartTime=0.500000
         MaxParticles=3
         StartLocationRange=(X=(Min=-10.000000,Max=10.000000),Y=(Min=-10.000000,Max=10.000000))
         StartSizeRange=(X=(Min=50.000000,Max=50.000000),Y=(Min=400.000000,Max=500.000000),Z=(Min=50.000000,Max=50.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'Potion_T.Potion1_04'
         LifetimeRange=(Min=1.000000,Max=1.000000)
         StartVelocityRange=(X=(Min=-1.000000,Max=1.000000),Y=(Min=-1.000000,Max=1.000000),Z=(Max=100.000000))
     End Object
     Emitters(4)=SpriteEmitter'ActiveFx.CrashSword_Casting.SpriteEmitter48'

     Begin Object Class=MeshEmitter Name=MeshEmitter31
         StaticMesh=StaticMesh'Potion_M.PotionY2_01'
         UseParticleColor=True
         FadeOut=True
         RespawnDeadParticles=False
         AutomaticInitialSpawning=False
         FadeOutStartTime=0.300000
         MaxParticles=20
         StartLocationOffset=(Z=-180.000000)
         SizeScale(1)=(RelativeTime=0.500000,RelativeSize=2.000000)
         SizeScale(2)=(RelativeTime=1.000000,RelativeSize=1.900000)
         StartSizeRange=(X=(Max=1.500000))
         InitialParticlesPerSecond=20.000000
         Texture=None
         LifetimeRange=(Min=0.010000,Max=0.050000)
     End Object
     Emitters(5)=MeshEmitter'ActiveFx.CrashSword_Casting.MeshEmitter31'

     Begin Object Class=MeshEmitter Name=MeshEmitter17
         StaticMesh=StaticMesh'Potion_M.Potion2_01'
         UseParticleColor=True
         FadeOut=True
         RespawnDeadParticles=False
         AutomaticInitialSpawning=False
         FadeOutStartTime=0.300000
         MaxParticles=1
         StartLocationOffset=(Z=-180.000000)
         StartSizeRange=(Z=(Min=2.000000,Max=2.000000))
         InitialParticlesPerSecond=20.000000
         Texture=None
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(6)=MeshEmitter'ActiveFx.CrashSword_Casting.MeshEmitter17'

     bLightChanged=True
     bNoDelete=False
     Region=(iLeaf=2,ZoneNumber=1)
     Tag="CrashSword_Casting"
     Location=(X=-1.780764,Y=-404.507904,Z=0.891140)
     bSelected=True
     SpawnSoundString="ActiveSound.Demolition_Casting"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

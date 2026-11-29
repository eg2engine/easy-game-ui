class Nightmare extends SepEmitter;

function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 5, false, 128, 1, false);
}

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter21
         UseDirectionAs=PTDU_Normal
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         DampRotation=True
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=5
         StartLocationOffset=(Z=-80.000000)
         StartLocationRange=(X=(Min=-70.000000,Max=70.000000),Y=(Min=-70.000000,Max=70.000000),Z=(Min=-5.000000,Max=5.000000))
         StartLocationPolarRange=(Z=(Min=10.000000,Max=500.000000))
         RotationDampingFactorRange=(Z=(Min=10.000000,Max=10.000000))
         RotationNormal=(Y=1.000000)
         SizeScale(0)=(RelativeTime=0.010000,RelativeSize=10.000000)
         SizeScale(1)=(RelativeTime=3.000000,RelativeSize=1.000000)
         StartSizeRange=(X=(Min=270.000000,Max=320.000000))
         InitialParticlesPerSecond=15.000000
         DrawStyle=PTDS_Darken
         Texture=Texture'T-Effect.Waterspray.Wspray001'
         LifetimeRange=(Min=2.000000,Max=2.000000)
         InitialDelayRange=(Min=0.100000,Max=0.100000)
     End Object
     Emitters(0)=SpriteEmitter'ActiveFx.Nightmare.SpriteEmitter21'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter22
         FadeOut=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=30
         StartLocationRange=(X=(Min=-130.000000,Max=130.000000),Y=(Min=-130.000000,Max=130.000000),Z=(Min=-70.000000,Max=120.000000))
         StartSpinRange=(X=(Max=50.000000))
         StartSizeRange=(X=(Min=50.000000,Max=140.000000))
         InitialParticlesPerSecond=30.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'ActiveSkill_T.DeadlyMeshT6'
         LifetimeRange=(Min=0.100000,Max=0.300000)
     End Object
     Emitters(1)=SpriteEmitter'ActiveFx.Nightmare.SpriteEmitter22'

     Begin Object Class=MeshEmitter Name=MeshEmitter16
         StaticMesh=StaticMesh'ACSkill_M.Nightmare_M01_2'
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         DampRotation=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(X=-250.000000,Z=-200.000000)
         StartLocationRange=(X=(Min=-20.000000,Max=20.000000),Y=(Min=-20.000000,Max=20.000000),Z=(Min=-70.000000,Max=-60.000000))
         SpinCCWorCW=(X=0.000000,Y=0.000000,Z=0.000000)
         StartSpinRange=(Y=(Min=7000.000000,Max=7000.000000))
         StartSizeRange=(X=(Min=5.000000,Max=7.000000),Y=(Min=5.000000,Max=7.000000),Z=(Min=5.000000,Max=7.000000))
         InitialParticlesPerSecond=20.000000
         LifetimeRange=(Min=0.700000,Max=0.650000)
         InitialDelayRange=(Min=0.050000,Max=0.050000)
         StartVelocityRange=(X=(Min=2500.000000,Max=2500.000000),Z=(Min=2500.000000,Max=2500.000000))
         VelocityLossRange=(X=(Min=40.000000,Max=40.000000),Z=(Min=40.000000,Max=40.000000))
     End Object
     Emitters(2)=MeshEmitter'ActiveFx.Nightmare.MeshEmitter16'

     Begin Object Class=MeshEmitter Name=MeshEmitter17
         StaticMesh=StaticMesh'ACSkill_M.Nightmare_M01_2'
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         AutomaticInitialSpawning=False
         FadeOutStartTime=0.025000
         MaxParticles=1
         StartLocationOffset=(Y=-250.000000,Z=-200.000000)
         StartLocationRange=(X=(Min=-20.000000,Max=20.000000),Y=(Min=-20.000000,Max=20.000000),Z=(Min=-70.000000,Max=-60.000000))
         StartSpinRange=(X=(Min=-16384.000000,Max=-16384.000000),Y=(Min=7500.000000,Max=7500.000000))
         StartSizeRange=(X=(Min=5.000000,Max=7.000000),Y=(Min=5.000000,Max=7.000000),Z=(Min=5.000000,Max=7.000000))
         InitialParticlesPerSecond=20.000000
         LifetimeRange=(Min=0.700000,Max=0.650000)
         InitialDelayRange=(Min=0.200000,Max=0.200000)
         StartVelocityRange=(Y=(Min=2500.000000,Max=2500.000000),Z=(Min=2500.000000,Max=2500.000000))
         VelocityLossRange=(Y=(Min=30.000000,Max=30.000000),Z=(Min=30.000000,Max=30.000000))
     End Object
     Emitters(3)=MeshEmitter'ActiveFx.Nightmare.MeshEmitter17'

     Begin Object Class=MeshEmitter Name=MeshEmitter18
         StaticMesh=StaticMesh'ACSkill_M.Nightmare_M01_2'
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(X=250.000000,Z=-200.000000)
         StartLocationRange=(X=(Min=-20.000000,Max=20.000000),Y=(Min=-20.000000,Max=20.000000),Z=(Min=-70.000000,Max=-60.000000))
         SpinCCWorCW=(X=0.000000,Y=0.000000,Z=1.000000)
         StartSpinRange=(X=(Min=32768.000000,Max=32768.000000),Y=(Min=7000.000000,Max=7000.000000))
         StartSizeRange=(X=(Min=5.000000,Max=7.000000),Y=(Min=5.000000,Max=7.000000),Z=(Min=5.000000,Max=7.000000))
         InitialParticlesPerSecond=20.000000
         SecondsBeforeInactive=0.100000
         LifetimeRange=(Min=0.700000,Max=0.650000)
         InitialDelayRange=(Min=0.300000,Max=0.300000)
         StartVelocityRange=(X=(Min=-2500.000000,Max=-2500.000000),Z=(Min=2500.000000,Max=2500.000000))
         VelocityLossRange=(X=(Min=40.000000,Max=40.000000),Z=(Min=40.000000,Max=40.000000))
     End Object
     Emitters(4)=MeshEmitter'ActiveFx.Nightmare.MeshEmitter18'

     Begin Object Class=MeshEmitter Name=MeshEmitter19
         StaticMesh=StaticMesh'ACSkill_M.Nightmare_M01_2'
         FadeOut=True
         RespawnDeadParticles=False
         SpinParticles=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(Y=250.000000,Z=-200.000000)
         StartLocationRange=(X=(Min=-20.000000,Max=20.000000),Y=(Min=-20.000000,Max=20.000000),Z=(Min=-70.000000,Max=-60.000000))
         StartSpinRange=(X=(Min=16384.000000,Max=16384.000000),Y=(Min=7000.000000,Max=7000.000000))
         StartSizeRange=(X=(Min=5.000000,Max=7.000000),Y=(Min=5.000000,Max=7.000000),Z=(Min=5.000000,Max=7.000000))
         InitialParticlesPerSecond=20.000000
         LifetimeRange=(Min=0.500000,Max=0.500000)
         InitialDelayRange=(Min=0.400000,Max=0.500000)
         StartVelocityRange=(Y=(Min=-2500.000000,Max=-2500.000000),Z=(Min=2500.000000,Max=2500.000000))
         VelocityLossRange=(Y=(Min=35.000000,Max=35.000000),Z=(Min=35.000000,Max=35.000000))
     End Object
     Emitters(5)=MeshEmitter'ActiveFx.Nightmare.MeshEmitter19'

     Begin Object Class=MeshEmitter Name=MeshEmitter20
         StaticMesh=StaticMesh'ACSkill_M.Nightmare_M02_1'
         FadeOut=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(X=-130.000000,Z=-90.000000)
         StartSpinRange=(X=(Max=16384.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=1.500000)
         StartSizeRange=(X=(Min=2.000000,Max=2.000000),Y=(Min=2.000000,Max=2.000000),Z=(Min=2.000000,Max=2.000000))
         InitialParticlesPerSecond=10.000000
         LifetimeRange=(Min=0.300000,Max=0.300000)
     End Object
     Emitters(6)=MeshEmitter'ActiveFx.Nightmare.MeshEmitter20'

     Begin Object Class=MeshEmitter Name=MeshEmitter21
         StaticMesh=StaticMesh'ACSkill_M.Nightmare_M02_1'
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(Y=-130.000000,Z=-90.000000)
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=1.500000)
         StartSizeRange=(X=(Min=2.000000,Max=2.000000),Y=(Min=2.000000,Max=2.000000),Z=(Min=2.000000,Max=2.000000))
         InitialParticlesPerSecond=20.000000
         LifetimeRange=(Min=0.300000,Max=0.300000)
         InitialDelayRange=(Min=0.160000,Max=0.160000)
     End Object
     Emitters(7)=MeshEmitter'ActiveFx.Nightmare.MeshEmitter21'

     Begin Object Class=MeshEmitter Name=MeshEmitter22
         StaticMesh=StaticMesh'ACSkill_M.Nightmare_M02_1'
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(X=130.000000,Z=-90.000000)
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=1.500000)
         StartSizeRange=(X=(Min=2.000000,Max=2.000000),Y=(Min=2.000000,Max=2.000000),Z=(Min=2.000000,Max=2.000000))
         InitialParticlesPerSecond=20.000000
         LifetimeRange=(Min=0.300000,Max=0.300000)
         InitialDelayRange=(Min=0.250000,Max=0.250000)
     End Object
     Emitters(8)=MeshEmitter'ActiveFx.Nightmare.MeshEmitter22'

     Begin Object Class=MeshEmitter Name=MeshEmitter23
         StaticMesh=StaticMesh'ACSkill_M.Nightmare_M02_1'
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         MaxParticles=1
         StartLocationOffset=(Y=130.000000,Z=-90.000000)
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=1.500000)
         StartSizeRange=(X=(Min=2.000000,Max=2.000000),Y=(Min=2.000000,Max=2.000000),Z=(Min=2.000000,Max=2.000000))
         LifetimeRange=(Min=0.300000,Max=0.300000)
         InitialDelayRange=(Min=0.350000,Max=0.350000)
     End Object
     Emitters(9)=MeshEmitter'ActiveFx.Nightmare.MeshEmitter23'

     bLightChanged=True
     bNoDelete=False
     Region=(iLeaf=1,ZoneNumber=1)
     Tag="Active_Nightmare"
     Location=(X=-9.515233,Y=-327.085236,Z=-33.758923)
     bSelected=True
     SpawnSoundString="ActiveSound.Nightmare_Explosion"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

class Cancelation_Explo extends Trans_Explo;

function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 6, false, 128, 1, false);
}

defaultproperties
{
     Begin Object Class=MeshEmitter Name=MeshEmitter5
         StaticMesh=StaticMesh'Blue_M.CancelationSM1'
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=300.000000)
         FadeOutStartTime=0.600000
         FadeInEndTime=0.300000
         MaxParticles=1
         StartLocationOffset=(Z=15.000000)
         SpinsPerSecondRange=(X=(Min=1.500000,Max=3.000000))
         StartSizeRange=(X=(Min=0.800000,Max=1.200000),Y=(Min=0.800000,Max=1.200000),Z=(Min=1.500000,Max=1.500000))
         InitialParticlesPerSecond=20.000000
         LifetimeRange=(Min=1.200000,Max=1.200000)
     End Object
     Emitters(0)=MeshEmitter'TransFx.Cancelation_Explo.MeshEmitter5'

     Begin Object Class=MeshEmitter Name=MeshEmitter6
         StaticMesh=StaticMesh'Blue_M.FreezingCircle1SM'
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=300.000000)
         FadeOutStartTime=0.700000
         FadeInEndTime=0.300000
         MaxParticles=2
         SpinsPerSecondRange=(X=(Min=1.500000,Max=2.000000))
         StartSpinRange=(X=(Max=50.000000))
         StartSizeRange=(X=(Max=1.200000),Y=(Max=1.200000),Z=(Max=1.200000))
         InitialParticlesPerSecond=15.000000
         LifetimeRange=(Min=1.200000,Max=1.200000)
     End Object
     Emitters(1)=MeshEmitter'TransFx.Cancelation_Explo.MeshEmitter6'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter25
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         UniformSize=True
         Acceleration=(Z=300.000000)
         FadeOutStartTime=0.200000
         FadeInEndTime=0.050000
         MaxParticles=40
         StartLocationOffset=(Z=50.000000)
         StartLocationRange=(X=(Min=-40.000000,Max=40.000000),Y=(Min=-40.000000,Max=40.000000),Z=(Min=-40.000000,Max=40.000000))
         StartSizeRange=(X=(Min=10.000000,Max=20.000000))
         DrawStyle=PTDS_Brighten
         Texture=Texture'Blue_T.Bcasting2'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(2)=SpriteEmitter'TransFx.Cancelation_Explo.SpriteEmitter25'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter26
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         FadeOutStartTime=0.200000
         FadeInEndTime=0.050000
         MaxParticles=1
         StartLocationOffset=(Z=250.000000)
         InitialParticlesPerSecond=15.000000
         Texture=Texture'Blue_T.FlowerShock'
         LifetimeRange=(Min=0.500000,Max=0.500000)
         InitialDelayRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(3)=SpriteEmitter'TransFx.Cancelation_Explo.SpriteEmitter26'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter27
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         FadeOutStartTime=0.300000
         StartLocationOffset=(Z=250.000000)
         StartSizeRange=(X=(Min=15.000000,Max=20.000000),Y=(Min=15.000000,Max=20.000000),Z=(Min=15.000000,Max=20.000000))
         InitialParticlesPerSecond=200.000000
         Texture=Texture'Blue_T.FCircleLStart'
         LifetimeRange=(Min=0.600000,Max=0.600000)
         InitialDelayRange=(Min=1.000000,Max=1.000000)
         StartVelocityRange=(X=(Min=-200.000000,Max=200.000000),Y=(Min=-200.000000,Max=200.000000),Z=(Min=-200.000000,Max=200.000000))
     End Object
     Emitters(4)=SpriteEmitter'TransFx.Cancelation_Explo.SpriteEmitter27'

     bLightChanged=True
     Region=(ZoneNumber=1)
     Tag="Blue_Cancelation_Explosion"
     Location=(X=-67.823441,Y=-196.166321,Z=-423.635651)
     bSelected=True
     SpawnSoundString="ActiveSound.Cancelration_Target"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

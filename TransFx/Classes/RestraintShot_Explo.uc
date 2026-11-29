class RestraintShot_Explo extends Trans_Explo;

function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 5, false, 128, 1, false);
}

defaultproperties
{
     Begin Object Class=MeshEmitter Name=MeshEmitter3
         StaticMesh=StaticMesh'NepArrow_M.Bow_RDriad_ExplosionMesh'
         UseMeshBlendMode=False
         UseParticleColor=True
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         AutomaticInitialSpawning=False
         Acceleration=(Z=-120.000000)
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutFactor=(W=0.000000,X=0.100000,Y=0.100000,Z=0.100000)
         FadeOutStartTime=0.010000
         CoordinateSystem=PTCS_Relative
         MaxParticles=1
         StartLocationOffset=(Z=-40.000000)
         StartSizeRange=(X=(Min=2.000000,Max=2.000000),Y=(Min=2.000000,Max=2.000000),Z=(Min=2.000000,Max=2.000000))
         InitialParticlesPerSecond=20.000000
         StartVelocityRange=(Z=(Min=80.000000,Max=80.000000))
     End Object
     Emitters(0)=MeshEmitter'TransFx.RestraintShot_Explo.MeshEmitter3'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter36
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=-60.000000)
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         MaxParticles=8
         StartLocationOffset=(X=10.000000,Z=-50.000000)
         StartLocationRange=(X=(Min=-50.000000,Max=50.000000),Y=(Min=-50.000000,Max=50.000000),Z=(Min=-50.000000,Max=160.000000))
         SpinsPerSecondRange=(X=(Min=-0.800000,Max=0.800000))
         StartSizeRange=(X=(Min=5.000000,Max=20.000000),Y=(Min=5.000000,Max=20.000000),Z=(Min=5.000000,Max=20.000000))
         InitialParticlesPerSecond=15.000000
         Texture=Texture'NepArrow_T.TailSpakle'
         SecondsBeforeInactive=0.100000
         StartVelocityRange=(X=(Min=-30.000000,Max=30.000000),Y=(Min=-30.000000,Max=30.000000),Z=(Min=60.000000,Max=180.000000))
     End Object
     Emitters(1)=SpriteEmitter'TransFx.RestraintShot_Explo.SpriteEmitter36'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter37
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=-60.000000)
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         CoordinateSystem=PTCS_Relative
         MaxParticles=12
         StartLocationOffset=(X=10.000000,Z=-50.000000)
         StartLocationRange=(X=(Min=-50.000000,Max=50.000000),Y=(Min=-50.000000,Max=50.000000),Z=(Min=-50.000000,Max=160.000000))
         SpinsPerSecondRange=(X=(Min=-1.000000,Max=1.000000))
         StartSpinRange=(X=(Min=-1.000000,Max=1.000000))
         StartSizeRange=(X=(Min=10.000000,Max=30.000000),Y=(Min=10.000000,Max=30.000000),Z=(Min=10.000000,Max=30.000000))
         InitialParticlesPerSecond=20.000000
         Texture=Texture'NepArrow_T.TripleHitFlare'
         SecondsBeforeInactive=0.100000
         StartVelocityRange=(X=(Min=-30.000000,Max=30.000000),Y=(Min=-30.000000,Max=30.000000),Z=(Min=80.000000,Max=150.000000))
     End Object
     Emitters(2)=SpriteEmitter'TransFx.RestraintShot_Explo.SpriteEmitter37'

     bLightChanged=True
     Region=(ZoneNumber=1)
     Tag="Bow_RDriad_Explosion"
     Location=(X=-77.989220,Y=58.448532,Z=-427.185059)
     bSelected=True
     SpawnSoundString="ActiveSound.RestraintShot_Target"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

class ColdReflection_Casting extends SepEmitter;

function PlaySpawnSound(Sound Snd)
{
	//PlaySound(Snd, SLOT_None, 5, false, 128, 1, false);
//	PlaySound(Snd, SLOT_None, 5, false, 512, 1, false);
}

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter317
         FadeOut=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=-50.000000)
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.400000
         MaxParticles=5
         StartLocationOffset=(Z=35.000000)
         StartLocationRange=(X=(Min=-85.000000,Max=85.000000),Y=(Min=-85.000000,Max=85.000000),Z=(Min=-50.000000,Max=50.000000))
         SpinsPerSecondRange=(X=(Min=-0.150000,Max=0.150000))
         StartSpinRange=(X=(Min=1.000000,Max=16384.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.200000,RelativeSize=2.000000)
         StartSizeRange=(X=(Min=40.000000,Max=90.000000))
         InitialParticlesPerSecond=50.000000
         Texture=Texture'Blue_T.IceCrystalT5'
         LifetimeRange=(Min=0.550000,Max=0.700000)
         StartVelocityRange=(X=(Min=-3000.000000,Max=3000.000000),Y=(Min=-3000.000000,Max=3000.000000))
         VelocityLossRange=(X=(Min=25.000000,Max=25.000000),Y=(Min=25.000000,Max=25.000000))
     End Object
     Emitters(0)=SpriteEmitter'ActiveFx.ColdReflection_Casting.SpriteEmitter317'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter318
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.100000
         MaxParticles=6
         StartLocationOffset=(Z=45.000000)
         StartLocationRange=(X=(Min=-45.000000,Max=45.000000),Y=(Min=-45.000000,Max=45.000000),Z=(Min=-15.000000,Max=15.000000))
         SpinsPerSecondRange=(X=(Min=-0.100000,Max=0.100000))
         StartSpinRange=(X=(Max=32768.000000))
         SizeScale(0)=(RelativeSize=1.500000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=8.500000)
         StartSizeRange=(X=(Min=50.000000,Max=65.000000))
         InitialParticlesPerSecond=60.000000
         Texture=Texture'Blue_T.BlueMeteoricT1'
         LifetimeRange=(Min=3.000000,Max=4.500000)
         StartVelocityRange=(X=(Min=-3000.000000,Max=3000.000000),Y=(Min=-3000.000000,Max=3000.000000),Z=(Min=30.000000,Max=40.000000))
         VelocityLossRange=(X=(Min=13.000000,Max=15.000000),Y=(Min=13.000000,Max=15.000000))
     End Object
     Emitters(1)=SpriteEmitter'ActiveFx.ColdReflection_Casting.SpriteEmitter318'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter319
         FadeOut=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=-65.000000)
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.600000
         StartLocationOffset=(Z=25.000000)
         StartLocationRange=(X=(Min=-100.000000,Max=100.000000),Y=(Min=-100.000000,Max=100.000000),Z=(Min=-30.000000,Max=60.000000))
         SpinsPerSecondRange=(X=(Min=-0.400000,Max=0.400000))
         StartSpinRange=(X=(Max=32768.000000))
         StartSizeRange=(X=(Min=5.000000,Max=35.000000))
         InitialParticlesPerSecond=100.000000
         Texture=Texture'Blue_T.IceCrystalT5'
         LifetimeRange=(Min=0.650000,Max=0.900000)
         InitialDelayRange=(Min=0.100000,Max=0.100000)
         StartVelocityRange=(X=(Min=-3000.000000,Max=3000.000000),Y=(Min=-3000.000000,Max=3000.000000))
         VelocityLossRange=(X=(Min=17.000000,Max=18.000000),Y=(Min=17.000000,Max=18.000000))
     End Object
     Emitters(2)=SpriteEmitter'ActiveFx.ColdReflection_Casting.SpriteEmitter319'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter320
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.500000
         MaxParticles=1
         StartLocationOffset=(Z=30.000000)
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.300000,RelativeSize=4.000000)
         StartSizeRange=(X=(Min=70.000000,Max=70.000000))
         InitialParticlesPerSecond=20.000000
         Texture=Texture'Blue_T.FrozenGas_6'
         LifetimeRange=(Min=0.600000,Max=0.600000)
     End Object
     Emitters(3)=SpriteEmitter'ActiveFx.ColdReflection_Casting.SpriteEmitter320'

     bLightChanged=True
     bNoDelete=False
     Region=(iLeaf=2,ZoneNumber=1)
     Tag="ColdReflection_Casting"
     Location=(X=-1.780764,Y=-404.507904,Z=-33.891140)
     bSelected=True
     SpawnSoundString="ActiveSound.ColdReflection_Casting"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

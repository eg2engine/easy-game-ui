class BlueFull_Casting extends SepEmitter;

function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 5, false, 128, 1, false);
}

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter2
         FadeOut=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=-20.000000)
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         MaxParticles=5
         StartLocationRange=(X=(Min=-150.000000,Max=150.000000),Y=(Min=-150.000000,Max=150.000000))
         StartSpinRange=(X=(Min=1.000000,Max=16384.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.400000,RelativeSize=4.000000)
         StartSizeRange=(X=(Min=80.000000))
         InitialParticlesPerSecond=40.000000
         Texture=Texture'Blue_T.IceCrystalT5'
         LifetimeRange=(Min=0.600000,Max=0.600000)
         StartVelocityRange=(X=(Min=-3000.000000,Max=3000.000000),Y=(Min=-3000.000000,Max=3000.000000))
         VelocityLossRange=(X=(Min=25.000000,Max=25.000000),Y=(Min=25.000000,Max=25.000000))
     End Object
     Emitters(0)=SpriteEmitter'ActiveFx.BlueFull_Casting.SpriteEmitter2'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter3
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
         MaxParticles=4
         StartLocationRange=(X=(Min=-50.000000,Max=50.000000),Y=(Min=-50.000000,Max=50.000000),Z=(Min=-10.000000,Max=10.000000))
         StartSpinRange=(X=(Max=32768.000000))
         SizeScale(0)=(RelativeSize=2.500000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=40.000000)
         StartSizeRange=(X=(Min=40.000000,Max=70.000000))
         InitialParticlesPerSecond=100.000000
         Texture=Texture'Blue_T.BlueMeteoricT1'
         LifetimeRange=(Min=3.000000,Max=4.500000)
         StartVelocityRange=(X=(Min=-3000.000000,Max=3000.000000),Y=(Min=-3000.000000,Max=3000.000000),Z=(Min=30.000000,Max=40.000000))
         VelocityLossRange=(X=(Min=13.000000,Max=15.000000),Y=(Min=13.000000,Max=15.000000))
     End Object
     Emitters(1)=SpriteEmitter'ActiveFx.BlueFull_Casting.SpriteEmitter3'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter4
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=-20.000000)
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         MaxParticles=15
         StartLocationRange=(X=(Min=-50.000000,Max=50.000000),Y=(Min=-50.000000,Max=50.000000),Z=(Min=-10.000000,Max=50.000000))
         StartSpinRange=(X=(Max=32768.000000))
         StartSizeRange=(X=(Min=40.000000,Max=120.000000))
         InitialParticlesPerSecond=150.000000
         Texture=Texture'Blue_T.IceCrystalT5'
         LifetimeRange=(Min=0.600000,Max=0.600000)
         StartVelocityRange=(X=(Min=-3000.000000,Max=3000.000000),Y=(Min=-3000.000000,Max=3000.000000))
         VelocityLossRange=(X=(Min=17.000000,Max=18.000000),Y=(Min=17.000000,Max=18.000000))
     End Object
     Emitters(2)=SpriteEmitter'ActiveFx.BlueFull_Casting.SpriteEmitter4'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter5
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         MaxParticles=1
         SizeScale(0)=(RelativeSize=20.000000)
         SizeScale(1)=(RelativeTime=0.600000,RelativeSize=8.000000)
         StartSizeRange=(X=(Min=50.000000,Max=50.000000))
         InitialParticlesPerSecond=20.000000
         Texture=Texture'Blue_T.FrozenGas_6'
         LifetimeRange=(Min=0.600000,Max=0.600000)
     End Object
     Emitters(3)=SpriteEmitter'ActiveFx.BlueFull_Casting.SpriteEmitter5'

     bLightChanged=True
     bNoDelete=False
     Region=(iLeaf=2,ZoneNumber=1)
     Tag="BlueFull_Casting"
     Location=(X=-1.780764,Y=-404.507904,Z=-33.891140)
     bSelected=True
     SpawnSoundString="ActiveSound.ColdReflection_Target"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

class Demolition_Casting extends SepEmitter;

function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 5, false, 128, 1, false);
}

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter54
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(Y=-80.000000,Z=150.000000)
         SpinCCWorCW=(X=1.000000,Y=0.000000,Z=0.000000)
         SpinsPerSecondRange=(X=(Min=0.100000,Max=0.100000))
         SizeScale(0)=(RelativeSize=2.000000)
         SizeScale(1)=(RelativeTime=1.010000,RelativeSize=1.000000)
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Darken
         Texture=Texture'ActiveSkill_T.Shockwave7_1DT'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(0)=SpriteEmitter'ActiveFx.Demolition_Casting.SpriteEmitter54'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter55
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(Y=-80.000000,Z=150.000000)
         SpinsPerSecondRange=(X=(Min=0.300000,Max=0.300000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.500000,RelativeSize=10.000000)
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Darken
         Texture=Texture'ActiveSkill_T.RainFirstExp1'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(1)=SpriteEmitter'ActiveFx.Demolition_Casting.SpriteEmitter55'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter56
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=1
         StartLocationOffset=(Y=-80.000000,Z=150.000000)
         SpinCCWorCW=(X=-1.000000,Y=0.000000,Z=0.000000)
         SpinsPerSecondRange=(X=(Min=2.500000,Max=2.500000))
         SizeScale(0)=(RelativeSize=20.000000)
         SizeScale(1)=(RelativeTime=0.600000,RelativeSize=0.500000)
         SizeScale(2)=(RelativeTime=1.100000,RelativeSize=0.500000)
         StartSizeRange=(X=(Min=10.000000,Max=10.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Darken
         Texture=Texture'ACSkill_M.DemolitionT05'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(2)=SpriteEmitter'ActiveFx.Demolition_Casting.SpriteEmitter56'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter57
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         MaxParticles=5
         StartLocationOffset=(Y=-80.000000,Z=150.000000)
         StartLocationRange=(X=(Min=-5.000000,Max=5.000000),Y=(Min=-5.000000,Max=5.000000),Z=(Min=-5.000000,Max=5.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.500000,RelativeSize=0.100000)
         InitialParticlesPerSecond=10000.000000
         DrawStyle=PTDS_Darken
         Texture=Texture'ACSkill_M.DemolitionT03'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(3)=SpriteEmitter'ActiveFx.Demolition_Casting.SpriteEmitter57'

     bLightChanged=True
     bNoDelete=False
     Region=(iLeaf=2,ZoneNumber=1)
     Tag="Demolition_Casting"
     Location=(X=32.000000,Y=-400.000000,Z=-35.090298)
     bSelected=True
     SpawnSoundString="ActiveSound.Demolition_Casting"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

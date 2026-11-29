class RegionHealing extends SepEmitter;

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter35
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         BlendBetweenSubdivisions=True
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=1.950000
         FadeInEndTime=0.210000
         MaxParticles=100
         StartLocationRange=(X=(Min=-500.000000,Max=500.000000),Y=(Min=-500.000000,Max=500.000000))
         StartLocationShape=PTLS_Sphere
         SphereRadiusRange=(Max=800.000000)
         SpinsPerSecondRange=(X=(Min=-0.100000,Max=0.100000))
         StartSizeRange=(X=(Min=50.000000,Max=70.000000))
         InitialParticlesPerSecond=200.000000
         DrawStyle=PTDS_Darken
         Texture=Texture'EF_Skill.DarkHeal'
         TextureUSubdivisions=2
         TextureVSubdivisions=1
         SubdivisionEnd=12
         LifetimeRange=(Min=2.000000,Max=3.000000)
         StartVelocityRange=(Z=(Min=10.000000,Max=40.000000))
     End Object
     Emitters(0)=SpriteEmitter'MonsterFx.RegionHealing.SpriteEmitter35'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter36
         UseColorScale=True
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         BlendBetweenSubdivisions=True
         ColorScale(0)=(Color=(B=6,R=255,A=255))
         ColorScale(1)=(RelativeTime=0.521429,Color=(B=6,R=255,A=255))
         ColorScale(2)=(RelativeTime=1.000000,Color=(A=255))
         FadeOutStartTime=0.930000
         FadeInEndTime=0.660000
         MaxParticles=120
         StartLocationOffset=(Z=100.000000)
         StartLocationShape=PTLS_Sphere
         SphereRadiusRange=(Max=800.000000)
         SpinsPerSecondRange=(X=(Min=-0.010000,Max=0.010000))
         StartSizeRange=(X=(Min=40.000000,Max=60.000000))
         InitialParticlesPerSecond=120.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'EF_Skill.DarkHeal'
         TextureUSubdivisions=2
         TextureVSubdivisions=1
         SubdivisionStart=1
         SubdivisionEnd=2
         LifetimeRange=(Min=2.000000,Max=3.000000)
         InitialDelayRange=(Min=1.000000,Max=1.000000)
         StartVelocityRange=(Z=(Min=10.000000,Max=40.000000))
     End Object
     Emitters(1)=SpriteEmitter'MonsterFx.RegionHealing.SpriteEmitter36'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter37
         UseColorScale=True
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=20.000000)
         ColorScale(0)=(Color=(A=255))
         ColorScale(1)=(RelativeTime=0.300000,Color=(B=51,G=51,R=51,A=255))
         ColorScale(2)=(RelativeTime=1.000000,Color=(A=255))
         FadeOutStartTime=2.640000
         FadeInEndTime=1.120000
         MaxParticles=20
         StartLocationOffset=(Z=10.000000)
         StartLocationRange=(X=(Min=-300.000000,Max=300.000000),Y=(Min=-300.000000,Max=300.000000),Z=(Max=100.000000))
         SphereRadiusRange=(Max=400.000000)
         StartSizeRange=(X=(Max=300.000000),Z=(Min=300.000000,Max=300.000000))
         InitialParticlesPerSecond=200.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'EF_Skill.DarkHeal_Line03'
         StartVelocityRange=(Z=(Max=5.000000))
     End Object
     Emitters(2)=SpriteEmitter'MonsterFx.RegionHealing.SpriteEmitter37'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter38
         UseColorScale=True
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=0.007143,Color=(A=255))
         ColorScale(2)=(RelativeTime=0.571429,Color=(B=255,G=255,R=255,A=255))
         ColorScale(3)=(RelativeTime=1.000000,Color=(A=255))
         FadeOutStartTime=1.400000
         FadeInEndTime=1.400000
         MaxParticles=4
         StartLocationOffset=(Z=300.000000)
         StartLocationRange=(X=(Min=-50.000000,Max=50.000000),Y=(Min=-50.000000,Max=50.000000))
         StartLocationShape=PTLS_Sphere
         SphereRadiusRange=(Max=50.000000)
         StartSizeRange=(X=(Min=300.000000,Max=500.000000))
         InitialParticlesPerSecond=4.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'EF_Skill.DarkHeal_Line03'
         LifetimeRange=(Min=3.000000,Max=3.000000)
         StartVelocityRange=(Z=(Min=10.000000,Max=30.000000))
     End Object
     Emitters(3)=SpriteEmitter'MonsterFx.RegionHealing.SpriteEmitter38'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter39
         UseDirectionAs=PTDU_Normal
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=1.500000
         FadeInEndTime=0.450000
         MaxParticles=1
         SpinsPerSecondRange=(X=(Min=0.020000,Max=0.020000))
         StartSizeRange=(X=(Min=600.000000,Max=600.000000),Y=(Min=600.000000,Max=600.000000))
         InitialParticlesPerSecond=1.000000
         Texture=Texture'EF_Skill.DarkHeal_magicringae'
     End Object
     Emitters(4)=SpriteEmitter'MonsterFx.RegionHealing.SpriteEmitter39'

     bLightChanged=True
     bNoDelete=False
     Region=(iLeaf=1,ZoneNumber=1)
     Location=(X=-395.276703,Y=-438.042603,Z=-31.073191)
     bSelected=True
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

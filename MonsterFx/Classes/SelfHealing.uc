class SelfHealing extends SepEmitter;

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter21
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         StartLocationRange=(X=(Min=-15.000000,Max=15.000000),Y=(Min=-15.000000,Max=15.000000),Z=(Min=40.000000,Max=80.000000))
         SpinsPerSecondRange=(X=(Max=0.200000))
         StartSizeRange=(X=(Min=90.000000))
         InitialParticlesPerSecond=3.000000
         Texture=Texture'AllUseSkill_T.MetalEndureAtk_T03'
         StartVelocityRange=(X=(Min=-5.000000,Max=5.000000),Y=(Min=-5.000000,Max=5.000000),Z=(Min=5.000000,Max=10.000000))
     End Object
     Emitters(0)=SpriteEmitter'MonsterFx.SelfHealing.SpriteEmitter21'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter22
         UseColorScale=True
         UseSizeScale=True
         UniformSize=True
         ColorScale(0)=(RelativeTime=1.000000,Color=(B=1,G=1,R=61))
         MaxParticles=25
         StartLocationOffset=(X=15.000000,Y=15.000000)
         StartLocationRange=(X=(Min=-1.000000,Max=1.000000),Y=(Min=-1.000000,Max=1.000000),Z=(Min=40.000000,Max=80.000000))
         SpinsPerSecondRange=(X=(Max=0.200000))
         SizeScale(0)=(RelativeSize=5.000000)
         SizeScale(1)=(RelativeTime=3.000000,RelativeSize=1.000000)
         StartSizeRange=(X=(Min=113.000000,Max=115.000000))
         InitialParticlesPerSecond=5.000000
         Texture=Texture'AllUseSkill_T.MetalEndureAtk_T04'
         LifetimeRange=(Min=5.000000,Max=6.000000)
         StartVelocityRange=(X=(Min=4.000000,Max=5.000000),Y=(Min=4.000000,Max=5.000000),Z=(Min=15.000000,Max=20.000000))
     End Object
     Emitters(1)=SpriteEmitter'MonsterFx.SelfHealing.SpriteEmitter22'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter23
         FadeOut=True
         FadeIn=True
         UseSizeScale=True
         UniformSize=True
         MaxParticles=25
         StartLocationOffset=(X=-15.000000,Y=-15.000000)
         StartLocationRange=(X=(Min=-1.000000,Max=1.000000),Y=(Min=-1.000000,Max=1.000000),Z=(Min=40.000000,Max=80.000000))
         SizeScale(0)=(RelativeSize=5.000000)
         SizeScale(1)=(RelativeTime=3.000000,RelativeSize=1.000000)
         StartSizeRange=(X=(Min=113.000000,Max=115.000000))
         InitialParticlesPerSecond=5.000000
         Texture=Texture'AllUseSkill_T.MetalEndureAtk_T04'
         LifetimeRange=(Min=5.000000,Max=6.000000)
         StartVelocityRange=(X=(Min=-4.000000,Max=-5.000000),Y=(Min=-4.000000,Max=-5.000000),Z=(Min=15.000000,Max=20.000000))
     End Object
     Emitters(2)=SpriteEmitter'MonsterFx.SelfHealing.SpriteEmitter23'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter24
         FadeOut=True
         FadeIn=True
         UseSizeScale=True
         UniformSize=True
         MaxParticles=25
         StartLocationRange=(X=(Min=-5.000000,Max=5.000000),Y=(Min=-5.000000,Max=5.000000),Z=(Min=40.000000,Max=80.000000))
         SizeScale(0)=(RelativeSize=10.000000)
         SizeScale(1)=(RelativeTime=10.000000,RelativeSize=1.000000)
         StartSizeRange=(X=(Min=110.000000,Max=112.000000))
         ParticlesPerSecond=0.010000
         InitialParticlesPerSecond=10.000000
         Texture=Texture'AllUseSkill_T.MetalEndureAtk_T04'
         LifetimeRange=(Min=5.000000,Max=6.000000)
         StartVelocityRange=(X=(Min=-1.000000,Max=1.000000),Y=(Min=-1.000000,Max=1.000000),Z=(Min=15.000000,Max=20.000000))
     End Object
     Emitters(3)=SpriteEmitter'MonsterFx.SelfHealing.SpriteEmitter24'

     bLightChanged=True
     bNoDelete=False
     Region=(iLeaf=1,ZoneNumber=1)
     Location=(X=-395.276703,Y=-438.042603,Z=-31.073191)
     bSelected=True
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

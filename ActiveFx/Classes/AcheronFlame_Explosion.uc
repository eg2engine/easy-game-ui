class AcheronFlame_Explosion extends SepEmitter;

function PlaySpawnSound(Sound Snd)
{
	PlaySound(Snd, SLOT_None, 7, false, 512, 1, false);
}

defaultproperties
{
     Begin Object Class=SpriteEmitter Name=SpriteEmitter77
         UseDirectionAs=PTDU_Normal
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         StartLocationOffset=(Z=-90.000000)
         StartLocationRange=(X=(Min=-350.000000,Max=350.000000),Y=(Min=-350.000000,Max=350.000000),Z=(Min=-2.000000,Max=2.000000))
         StartSpinRange=(X=(Max=32768.000000))
         StartSizeRange=(X=(Min=300.000000,Max=400.000000))
         InitialParticlesPerSecond=100.000000
         DrawStyle=PTDS_AlphaBlend
         Texture=Texture'ACSkill_M.AcheronFlame_T02'
         LifetimeRange=(Min=2.000000,Max=2.000000)
     End Object
     Emitters(0)=SpriteEmitter'ActiveFx.AcheronFlame_Explosion.SpriteEmitter77'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter78
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         BlendBetweenSubdivisions=True
         UseSubdivisionScale=True
         UseRandomSubdivision=True
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         MaxParticles=45
         StartLocationOffset=(Z=-90.000000)
         StartLocationRange=(X=(Min=-300.000000,Max=300.000000),Y=(Min=-300.000000,Max=300.000000))
         StartSpinRange=(X=(Max=32768.000000))
         StartSizeRange=(X=(Min=150.000000,Max=300.000000))
         InitialParticlesPerSecond=60.000000
         DrawStyle=PTDS_AlphaBlend
         Texture=Texture'ACSkill_M.AcheronFlame_T05'
         TextureUSubdivisions=3
         TextureVSubdivisions=3
         LifetimeRange=(Min=0.300000,Max=0.300000)
         StartVelocityRange=(X=(Min=-200.000000,Max=200.000000),Y=(Min=-200.000000,Max=200.000000),Z=(Min=300.000000,Max=500.000000))
     End Object
     Emitters(1)=SpriteEmitter'ActiveFx.AcheronFlame_Explosion.SpriteEmitter78'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter79
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         BlendBetweenSubdivisions=True
         UseSubdivisionScale=True
         UseRandomSubdivision=True
         Acceleration=(Z=-1500.000000)
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         MaxParticles=40
         StartLocationOffset=(Z=-80.000000)
         StartLocationRange=(X=(Min=-300.000000,Max=300.000000),Y=(Min=-300.000000,Max=300.000000))
         SpinsPerSecondRange=(X=(Max=2.000000))
         StartSpinRange=(X=(Max=32768.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=0.500000,RelativeSize=1.000000)
         StartSizeRange=(X=(Min=10.000000,Max=35.000000))
         InitialParticlesPerSecond=100.000000
         DrawStyle=PTDS_AlphaBlend
         Texture=Texture'ACSkill_M.AcheronFlame_T06'
         TextureUSubdivisions=3
         TextureVSubdivisions=3
         LifetimeRange=(Min=1.000000,Max=1.000000)
         StartVelocityRange=(X=(Min=-350.000000,Max=350.000000),Y=(Min=-350.000000,Max=350.000000),Z=(Min=500.000000,Max=800.000000))
     End Object
     Emitters(2)=SpriteEmitter'ActiveFx.AcheronFlame_Explosion.SpriteEmitter79'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter80
         RespawnDeadParticles=False
         SpinParticles=True
         UniformSize=True
         AutomaticInitialSpawning=False
         BlendBetweenSubdivisions=True
         UseSubdivisionScale=True
         UseRandomSubdivision=True
         Acceleration=(Z=-1300.000000)
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         MaxParticles=25
         StartLocationOffset=(Z=-80.000000)
         StartLocationRange=(X=(Min=-300.000000,Max=300.000000),Y=(Min=-300.000000,Max=300.000000))
         SpinsPerSecondRange=(X=(Max=1.000000))
         StartSpinRange=(X=(Max=32768.000000))
         StartSizeRange=(X=(Min=3.000000,Max=20.000000))
         InitialParticlesPerSecond=100.000000
         DrawStyle=PTDS_AlphaBlend
         Texture=Texture'ACSkill_M.AcheronFlame_T04'
         TextureUSubdivisions=3
         TextureVSubdivisions=3
         LifetimeRange=(Min=1.000000,Max=1.000000)
         StartVelocityRange=(X=(Min=-400.000000,Max=400.000000),Y=(Min=-400.000000,Max=400.000000),Z=(Min=300.000000,Max=900.000000))
     End Object
     Emitters(3)=SpriteEmitter'ActiveFx.AcheronFlame_Explosion.SpriteEmitter80'

     bLightChanged=True
     bNoDelete=False
     Region=(ZoneNumber=1)
     Tag="AcheronFlame_Explosion"
     Location=(X=-60.390335,Y=-677.976013,Z=-33.677826)
     bSelected=True
     SpawnSoundString="ActiveSound.AcheronFlame_Explosion"
     // One-shot lifecycle: bounded fallback for inactive/empty effects.
     AutoDestroy=True
     LifeSpan=30.000000
}

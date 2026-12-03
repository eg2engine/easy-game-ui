class Active_BlastFist_Explosion extends Active_Explosion;


simulated function PostBeginPlay()
{
	local vector HitLocation, HitNormal;
	local actor HitActor;
	local vector Start, End;
	local int i;
	local float EmitOffset;

	Super.PostBeginPlay();

	Start = Location;
	End = Start;
	End.Z -= 1000;
	HitActor = Trace(HitLocation, HitNormal, End, Start, true);
	if (HitActor != None && (HitActor.bWorldGeometry || HitActor.IsA('TerrainInfo') || HitActor.IsA('StaticMeshActor'))) {
		EmitOffset = Location.Z - HitLocation.Z;
		for (i=0;i<Emitters.Length;i++) {
			if (i != 5 && i != 7 && i != 8 && i != 3)
				Emitters[i].StartLocationOffset.Z += -1 * EmitOffset;
			else if (i==5 || i == 7 || i == 8 || i == 3)
				Emitters[i].StartLocationOffset.Z += -1 * (EmitOffset - CollisionHeight/2);
		}
	}
}

function PlaySpawnSound(Sound Snd)
{
//	PlaySound(Snd, SLOT_None, 2.0f, false, 512.f, 1.0f, false);
	PlaySound(Snd, SLOT_None, 1.0f, false, 256.f, 1.0f, false);
}

defaultproperties
{
     Begin Object Class=MeshEmitter Name=MeshEmitter4
         StaticMesh=StaticMesh'ActiveSkill_M.NovaSM3'
         UseParticleColor=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.300000
         MaxParticles=1
         StartSpinRange=(X=(Min=-1.000000,Max=1.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=1.050000)
         StartSizeRange=(X=(Min=3.300000,Max=3.300000),Y=(Min=3.300000,Max=3.300000),Z=(Min=4.500000,Max=4.500000))
         InitialParticlesPerSecond=20.000000
         Texture=None
         LifetimeRange=(Min=0.500000,Max=0.500000)
     End Object
     Emitters(0)=MeshEmitter'ActiveFx.Active_BlastFist_Explosion.MeshEmitter4'

     Begin Object Class=MeshEmitter Name=MeshEmitter5
         StaticMesh=StaticMesh'ActiveSkill_M.Nova1SM'
         UseParticleColor=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.300000
         MaxParticles=1
         SpinCCWorCW=(X=0.000000,Y=0.000000,Z=0.000000)
         SpinsPerSecondRange=(X=(Min=0.100000,Max=0.200000))
         StartSpinRange=(X=(Min=-1.000000,Max=1.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=1.400000)
         StartSizeRange=(X=(Min=5.500000,Max=5.500000),Y=(Min=5.500000,Max=5.500000),Z=(Min=2.200000,Max=2.200000))
         InitialParticlesPerSecond=20.000000
         Texture=None
         LifetimeRange=(Min=0.550000,Max=0.550000)
     End Object
     Emitters(1)=MeshEmitter'ActiveFx.Active_BlastFist_Explosion.MeshEmitter5'

     Begin Object Class=MeshEmitter Name=MeshEmitter6
         StaticMesh=StaticMesh'ActiveSkill_M.NovaSM'
         UseParticleColor=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.200000
         MaxParticles=1
         SpinCCWorCW=(X=0.000000,Y=0.000000,Z=0.000000)
         SpinsPerSecondRange=(X=(Min=2.000000,Max=2.000000))
         StartSpinRange=(X=(Min=-1.000000,Max=1.000000))
         SizeScale(0)=(RelativeSize=0.700000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=1.800000)
         StartSizeRange=(X=(Min=3.000000,Max=3.000000),Y=(Min=3.000000,Max=3.000000),Z=(Min=4.000000,Max=4.000000))
         InitialParticlesPerSecond=20.000000
         Texture=None
         LifetimeRange=(Min=0.550000,Max=0.550000)
     End Object
     Emitters(2)=MeshEmitter'ActiveFx.Active_BlastFist_Explosion.MeshEmitter6'

     Begin Object Class=MeshEmitter Name=MeshEmitter7
         StaticMesh=StaticMesh'ActiveSkill_M.NovaSM5'
         UseParticleColor=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.300000
         MaxParticles=1
         StartSpinRange=(X=(Min=-1.000000,Max=1.000000))
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=1.050000)
         StartSizeRange=(X=(Min=4.300000,Max=4.300000),Y=(Min=4.300000,Max=4.300000),Z=(Min=2.500000,Max=2.500000))
         InitialParticlesPerSecond=20.000000
         Texture=None
         LifetimeRange=(Min=0.500000,Max=0.500000)
     End Object
     Emitters(3)=MeshEmitter'ActiveFx.Active_BlastFist_Explosion.MeshEmitter7'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter7
         UseDirectionAs=PTDU_Normal
         FadeOut=True
         RespawnDeadParticles=False
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.200000
         MaxParticles=1
         StartSizeRange=(X=(Min=200.000000,Max=200.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'ActiveSkill_T.Nova2Mark'
         LifetimeRange=(Min=0.500000,Max=0.500000)
     End Object
     Emitters(4)=SpriteEmitter'ActiveFx.Active_BlastFist_Explosion.SpriteEmitter7'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter8
         UseDirectionAs=PTDU_Normal
         UseColorScale=True
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=47,G=255,R=52))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=140,G=255,R=55))
         FadeOutStartTime=0.300000
         FadeInEndTime=0.500000
         MaxParticles=1
         SpinCCWorCW=(X=1.000000,Y=1.000000,Z=1.000000)
         SpinsPerSecondRange=(X=(Min=0.200000,Max=0.600000))
         StartSpinRange=(X=(Min=-180.000000,Max=180.000000))
         SizeScale(0)=(RelativeSize=2.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=4.000000)
         StartSizeRange=(X=(Min=120.000000,Max=150.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'ActiveSkill_T.NovaT14'
         LifetimeRange=(Min=0.700000,Max=0.700000)
     End Object
     Emitters(5)=SpriteEmitter'ActiveFx.Active_BlastFist_Explosion.SpriteEmitter8'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter9
         UseColorScale=True
         FadeOut=True
         FadeIn=True
         RespawnDeadParticles=False
         SpinParticles=True
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         Acceleration=(Z=50.000000)
         ColorScale(0)=(Color=(B=192,G=192,R=192))
         ColorScale(1)=(RelativeTime=1.000000)
         FadeOutStartTime=0.700000
         FadeInEndTime=0.400000
         MaxParticles=6
         StartLocationOffset=(Z=50.000000)
         StartLocationShape=PTLS_Sphere
         SphereRadiusRange=(Min=50.000000,Max=50.000000)
         SpinsPerSecondRange=(X=(Max=0.200000))
         StartSpinRange=(X=(Min=-90.000000,Max=90.000000))
         SizeScale(0)=(RelativeSize=0.500000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=3.000000)
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'ActiveSkill_T.Shockwave4'
         LifetimeRange=(Min=1.000000,Max=1.000000)
         StartVelocityRange=(X=(Min=-450.000000,Max=450.000000),Y=(Min=-450.000000,Max=450.000000))
     End Object
     Emitters(6)=SpriteEmitter'ActiveFx.Active_BlastFist_Explosion.SpriteEmitter9'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter10
         UseDirectionAs=PTDU_Normal
         UseColorScale=True
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=64,G=128,R=255))
         ColorScale(1)=(RelativeTime=1.000000)
         FadeOutStartTime=0.400000
         MaxParticles=1
         SizeScale(0)=(RelativeSize=0.500000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=5.000000)
         StartSizeRange=(X=(Min=200.000000,Max=200.000000))
         InitialParticlesPerSecond=10.000000
         Texture=Texture'ActiveSkill_T.NovaT16'
         LifetimeRange=(Min=1.000000,Max=1.000000)
     End Object
     Emitters(7)=SpriteEmitter'ActiveFx.Active_BlastFist_Explosion.SpriteEmitter10'

     Begin Object Class=SpriteEmitter Name=SpriteEmitter11
         UseDirectionAs=PTDU_Normal
         FadeOut=True
         RespawnDeadParticles=False
         UseSizeScale=True
         UseRegularSizeScale=False
         UniformSize=True
         AutomaticInitialSpawning=False
         ColorScale(0)=(Color=(B=255,G=255,R=255,A=255))
         ColorScale(1)=(RelativeTime=1.000000,Color=(B=255,G=255,R=255,A=255))
         FadeOutStartTime=0.350000
         MaxParticles=1
         SizeScale(0)=(RelativeSize=1.000000)
         SizeScale(1)=(RelativeTime=1.000000,RelativeSize=3.000000)
         StartSizeRange=(X=(Min=200.000000,Max=200.000000))
         InitialParticlesPerSecond=20.000000
         DrawStyle=PTDS_Brighten
         Texture=Texture'ActiveSkill_T.Nova_Shock1'
         LifetimeRange=(Min=0.700000,Max=0.700000)
     End Object
     Emitters(8)=SpriteEmitter'ActiveFx.Active_BlastFist_Explosion.SpriteEmitter11'

     layerLevel=8
     LifeSpan=3.000000
     bUnlit=False
     SpawnSoundString="ActiveSound.BlastFist_SubCasting"
}

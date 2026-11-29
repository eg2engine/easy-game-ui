#define _CRT_SECURE_NO_WARNINGS
#include <windows.h>
#include <cstdio>
#include <cwchar>
#include <cstring>
#include <initializer_list>
using B=unsigned char;
template<class T>T& at(void*p,int off){return *(T*)((B*)p+off);}
struct Arr{B**data;int num,cap;};
struct Str{wchar_t*data;int num,cap;};
static FILE*out;
static int deleteOffset;static unsigned deleteMask,destroyRequests;
using DestroyFn=int(__thiscall*)(void*,void*,int);
static DestroyFn realDestroy;
static int __fastcall captureDestroy(void*world,void*,void*actor,int force){++destroyRequests;return realDestroy(world,actor,force);}
using TickFn=int(__thiscall*)(void*,float,int);
static LONG fault(EXCEPTION_POINTERS*e){fprintf(out,"TICK_UNAVAILABLE code=%08lx pc=%p engine_rva=%08lx address=%p\n",e->ExceptionRecord->ExceptionCode,e->ExceptionRecord->ExceptionAddress,(DWORD)e->ExceptionRecord->ExceptionAddress-(DWORD)GetModuleHandleW(L"Engine.dll"),(void*)e->ExceptionRecord->ExceptionInformation[1]);fflush(out);return EXCEPTION_EXECUTE_HANDLER;}
static int safeTick(TickFn f,void*p){__try{return f(p,0.1f,0);}__except(fault(GetExceptionInformation())){ExitProcess(66);}}
static void check(bool c,const char*l){if(!c){fprintf(out,"FAIL %s\n",l);fflush(out);ExitProcess(65);}}
static void utf(const wchar_t*s){if(!s)s=L"";char b[4096];WideCharToMultiByte(CP_UTF8,0,s,-1,b,sizeof(b),0,0);fputs(b,out);}
#include "probe_cases.h"
extern "C" __declspec(dllexport) int __cdecl RunFxAudit(){
 const bool baseline=wcsstr(GetCommandLineW(),L"-baseline=1")!=0;
 out=fopen("fx-fix-native.tsv","wb");if(!out)return 70;
 HMODULE core=GetModuleHandleW(L"Core.dll"),engine=GetModuleHandleW(L"Engine.dll");
 auto load=(B*(__cdecl*)(void*,void*,const wchar_t*,const wchar_t*,unsigned,void*))GetProcAddress(core,"?StaticLoadObject@UObject@@SAPAV1@PAVUClass@@PAV1@PB_W2KPAVUPackageMap@@@Z");
 auto make=(B*(__cdecl*)(void*,void*,int,unsigned,void*,void*,void*))GetProcAddress(core,"?StaticConstructObject@UObject@@SAPAV1@PAVUClass@@PAV1@VFName@@K1PAVFOutputDevice@@1@Z");
 auto event=(void(__thiscall*)(void*,void*,void*,void*))GetProcAddress(core,"?ProcessEvent@UObject@@UAEXPAVUFunction@@PAX1@Z");
 auto name=(const wchar_t*(__thiscall*)(void*))GetProcAddress(core,"?GetName@UObject@@QBEPB_WXZ");
 auto objects=(Arr*)GetProcAddress(core,"?GObjObjects@UObject@@0V?$TArray@PAVUObject@@@@A");
 auto clsc=GetProcAddress(core,"?PrivateStaticClass@UClass@@0V1@A");
 auto transient=(B*(__cdecl*)())GetProcAddress(core,"?GetTransientPackage@UObject@@SAPAVUPackage@@XZ");
 auto error=*(void**)GetProcAddress(core,"?GError@@3PAVFOutputDeviceError@@A");
 check(load&&make&&event&&name&&objects&&clsc&&transient,"exports");
 auto klass=[&](const wchar_t*n){B*c=load(clsc,0,n,0,0,0);check(c!=0,"class load");return c;};
 auto field=[&](B*c,const wchar_t*n){for(B*k=c;k;k=at<B*>(k,0x2c))for(int i=0;i<objects->num;++i){B*p=objects->data[i];if(p&&at<B*>(p,0x1c)==k&&!_wcsicmp(name(p),n))return p;}return (B*)0;};
 auto offset=[&](B*c,const wchar_t*n){B*p=field(c,n);check(p!=0,"property");return at<int>(p,0x4c);};
 auto initExecution=(void(__thiscall*)(void*))GetProcAddress(core,"?InitExecution@UObject@@UAEXXZ");check(initExecution!=0,"actor execution setup");
 B*actorBase=klass(L"Engine.Actor");
 auto construct=[&](B*c,B*outer){B*p=make(c,outer?outer:transient(),0,0,0,error,0);check(p!=0,"construct");for(B*k=c;k;k=at<B*>(k,0x2c))if(k==actorBase){initExecution(p);break;}return p;};
 auto path=[&](B*p){const wchar_t*parts[12];int n=0;for(;p&&n<12;p=at<B*>(p,0x1c))parts[n++]=name(p);while(n){utf(parts[--n]);if(n)fputc('.',out);}};
 const wchar_t*books[]={L"BareFootBook",L"BareHandBook",L"BareSecondSkillBook",L"BlueBook",L"BlueSecondSkillBook",L"BlueSupportBook",L"BowBook",L"BowSecondSkillBook",L"MonsterBook",L"MonsterFxBook",L"OneHandBook",L"OneHandSecondSkillBook",L"RedBook",L"RedSecondSkillBook",L"RedSupportBook",L"SpiritBook",L"StaffBook"};
 for(auto b:books){wchar_t full[256];swprintf(full,256,L"SkillBooks.%s",b);klass(full);}
 B*skill=klass(L"Sephiroth.Skill");int count=0;
 for(int i=0;i<objects->num;++i){B*p=objects->data[i];if(!p)continue;bool is=false;for(B*c=at<B*>(p,0x28);c;c=at<B*>(c,0x2c))if(c==skill)is=true;if(!is)continue;
  fputs("SKILL\t",out);path(p);
  for(auto f:{L"SkillName",L"FullName",L"FullNameLocalized",L"CastEffect",L"FireEffect"}){fputc('\t',out);utf(at<Str>(p,offset(skill,f)).data);}
  for(auto f:{L"CastClass",L"FireClass",L"ExtraClass",L"SupportClass",L"SpiritClass"}){fputc('\t',out);path(at<B*>(p,offset(skill,f)));}
  fputc('\n',out);++count;
 }
 fprintf(out,"SKILL_COUNT\t%d\n",count);fflush(out);
 B*level=construct(klass(L"Engine.Level"),0);B*info=construct(klass(L"Engine.LevelInfo"),level);
 B*delField=field(klass(L"Engine.Actor"),L"bDeleteMe");deleteOffset=at<int>(delField,0x4c);deleteMask=at<unsigned>(delField,0x70);
 // Count calls while running the real ULevel::DestroyActor and actual scripts.
 realDestroy=(DestroyFn)GetProcAddress(engine,"?DestroyActor@ULevel@@UAEHPAVAActor@@H@Z");check(realDestroy!=0,"native destroy");
 static void*levelVtable[128];memcpy(levelVtable,at<void*>(level,0),sizeof(levelVtable));levelVtable[0xc4/4]=(void*)&captureDestroy;at<void*>(level,0)=levelVtable;
 at<B*>(info,0x9c)=level;at<B*>(info,0x98)=info;
 B*begun=field(klass(L"Engine.LevelInfo"),L"bBegunPlay");check(begun!=0,"world play flag");at<unsigned>(info,at<int>(begun,0x4c))|=at<unsigned>(begun,0x70);
 B*owner=construct(klass(L"Engine.Light"),level);at<B*>(owner,0x9c)=level;at<B*>(owner,0x98)=info;
 B*emitter=klass(L"Engine.Emitter");int lifeAt=offset(emitter,L"LifeSpan"),autoAt=offset(emitter,L"AutoDestroy");
 int*editor=(int*)GetProcAddress(core,"?GIsEditor@@3HA");check(editor!=0,"editor mode export");*editor=0;
 for(auto nm:{L"Tick",L"Timer",L"Expired",L"Destroyed",L"LostChild"}){char symbol[128]="?ENGINE_";char narrow[64];WideCharToMultiByte(CP_ACP,0,nm,-1,narrow,64,0,0);strcat(symbol,narrow);strcat(symbol,"@@3VFName@@A");void*dest=GetProcAddress(engine,symbol);B*fn=field(emitter,nm);if(dest&&fn)at<int>(dest,0)=at<int>(fn,0x24);}
 B*autoField=field(emitter,L"AutoDestroy");unsigned autoMask=at<unsigned>(autoField,0x70);
 fprintf(out,"OFFSETS life=%x auto=%x mask=%x\n",lifeAt,autoAt,autoMask);fflush(out);
 auto tick=(int(__thiscall*)(void*,float,int))GetProcAddress(engine,"?Tick@AEmitter@@UAEHMW4ELevelTick@@@Z");check(tick!=0,"tick");
 auto actorTick=(TickFn)GetProcAddress(engine,"?Tick@AActor@@UAEHMW4ELevelTick@@@Z");check(actorTick!=0,"actor tick");
 // The commandlet does not initialize the frame statistics sink used by Tick.
 // Supply scratch counters in this private process; effect logic is unchanged.
 static unsigned stats[65536]={};at<unsigned*>((B*)engine+0x5462e8,0)=stats+256;
 // Camera/quality lookup only: no real viewport, renderer, or network.
 B*gameEngine=construct(klass(L"Engine.GameEngine"),0);static B clientStub[1024]={},viewportStub[1024]={};
 B*viewports[1]={viewportStub};at<B*>(gameEngine,0x34)=clientStub;at<Arr>(clientStub,0x30)={viewports,1,1};at<B*>(viewportStub,0x34)=owner;
 at<B*>((B*)engine+0x404b44,0)=gameEngine;
 at<B*>(level,0x44)=gameEngine;
 auto initialState=[&](B*p){B*fn=field(at<B*>(p,0x28),L"SetInitialState");check(fn!=0,"initial state event");event(p,fn,0,0);};
 unsigned childCases=0,earlyCases=0,fallbackCases=0;
 for(auto full:tests){
  B*c=klass(full);B*p=construct(c,level);at<B*>(p,0x9c)=level;at<B*>(p,0x98)=info;
  bool isEmitter=false;for(B*k=c;k;k=at<B*>(k,0x2c))if(k==emitter)isEmitter=true;
  TickFn currentTick=isEmitter?tick:actorTick;
  at<B*>(p,offset(c,L"Owner"))=owner;
  B*shadowField=field(c,L"bActorShadows");at<unsigned>(p,at<int>(shadowField,0x4c))&=~at<unsigned>(shadowField,0x70);
  at<B*>(p,offset(c,L"SpawnSound"))=0;Str&snd=at<Str>(p,offset(c,L"SpawnSoundString"));if(snd.data){snd.data[0]=0;snd.num=1;}
  at<B*>(p,offset(c,L"Region"))=info;
  B*actors[4]={info,owner,p,0};at<Arr>(level,0x30)={actors,3,4};
  initialState(p);
  B*pb=field(c,L"PostBeginPlay");check(pb!=0,"postbegin");
  fputs("BEFORE_POST\t",out);utf(full);fprintf(out,"\tlife=%g\tauto=%u\n",at<float>(p,lifeAt),isEmitter&&!!(at<unsigned>(p,autoAt)&autoMask));fflush(out);
  event(p,pb,0,0);
  fputs("AFTER_POST\t",out);utf(full);fprintf(out,"\tlife=%g\tauto=%u\n",at<float>(p,lifeAt),isEmitter&&!!(at<unsigned>(p,autoAt)&autoMask));fflush(out);
  {
   B*del=field(c,L"bDeleteMe");int delAt=at<int>(del,0x4c);unsigned delMask=at<unsigned>(del,0x70);
   int timeAt=offset(klass(L"Engine.LevelInfo"),L"TimeSeconds"),renderAt=offset(c,L"LastRenderTime");
   int ticks=0;for(;ticks<600 && !(at<unsigned>(p,delAt)&delMask);++ticks){at<float>(info,timeAt)+=0.1f;at<float>(p,renderAt)=at<float>(info,timeAt);safeTick(currentTick,p);}
   if(baseline){
    bool finite=!wcscmp(full,L"RedFx.RED_FireBall_Explosion")||!wcscmp(full,L"ActiveFx.Thrust_Casting");
    check(!!(at<unsigned>(p,delAt)&delMask)==finite,"baseline lifecycle contrast");
    fputs("BASELINE_TICKS\t",out);utf(full);fprintf(out,"\tticks=%d\tdeleted=%u\tlife=%g\n",ticks,!!(at<unsigned>(p,delAt)&delMask),at<float>(p,lifeAt));fflush(out);continue;
   }
   check((at<unsigned>(p,delAt)&delMask)!=0,"effect retired within bounded time");
   if(!isEmitter){
    fputs("AFTER_TICKS\t",out);utf(full);fprintf(out,"\tticks=%d\tdeleted=%u\tlife=%g\n",ticks,!!(at<unsigned>(p,delAt)&delMask),at<float>(p,lifeAt));fflush(out);
    for(int scenario=0;scenario<3;++scenario){
     B*parent=construct(c,level);at<B*>(parent,0x9c)=level;at<B*>(parent,0x98)=info;
     B*first=construct(klass(L"ActiveFx.Thrust_Casting"),level);B*second=construct(klass(L"ActiveFx.Thrust_Casting"),level);B*unrelated=construct(klass(L"Engine.Light"),level);
     for(auto child:{first,second,unrelated}){at<B*>(child,0x9c)=level;at<B*>(child,0x98)=info;}
     at<B*>(first,offset(c,L"Owner"))=parent;at<B*>(second,offset(c,L"Owner"))=parent;at<B*>(unrelated,offset(c,L"Owner"))=owner;
     if(scenario==0){at<B*>(parent,offset(c,L"Drop"))=first;at<B*>(parent,offset(c,L"Explosion"))=second;}
     if(scenario==1)at<B*>(parent,offset(c,L"Drop"))=first;
     B*graph[8]={info,owner,parent,first,second,unrelated,0,0};at<Arr>(level,0x30)={graph,6,8};
     for(auto a:{parent,first,second,unrelated})initialState(a);
     check(captureDestroy(level,0,parent,0)!=0,"real parent destroy succeeded");
     check((at<unsigned>(parent,delAt)&delMask)!=0,"parent marked deleted");
     check((at<unsigned>(first,delAt)&delMask)!=0,"first owned child released");
     check((at<unsigned>(second,delAt)&delMask)!=0,"unregistered owned child released");
     check((at<unsigned>(unrelated,delAt)&delMask)==0,"unrelated effect preserved");
     check(at<B*>(parent,offset(c,L"Drop"))==0 && at<B*>(parent,offset(c,L"Explosion"))==0,"explicit child references cleared");
     ++childCases;
    }
    fputs("CHILD_CLEANUP\t",out);utf(full);fputs("\tscenarios=3\tpassed=1\n",out);fflush(out);continue;
   }
   Arr&ems=at<Arr>(p,offset(c,L"Emitters"));int initialized=0,active=0;
   B*pec=klass(L"Engine.ParticleEmitter");int actAt=offset(pec,L"ActiveParticles"),initAt=offset(pec,L"Initialized");unsigned initMask=at<unsigned>(field(pec,L"Initialized"),0x70);
   for(int j=0;j<ems.num;++j)if(ems.data[j]){active+=at<int>(ems.data[j],actAt);initialized+=!!(at<unsigned>(ems.data[j],initAt)&initMask);}
   fputs("AFTER_TICKS\t",out);utf(full);fprintf(out,"\tticks=%d\tdeleted=%u\tlife=%g\tinitialized=%d\tactive=%d\n",ticks,!!(at<unsigned>(p,delAt)&delMask),at<float>(p,lifeAt),initialized,active);fflush(out);
   bool repaired=wcscmp(full,L"RedFx.RED_FireBall_Explosion") && wcscmp(full,L"ActiveFx.Thrust_Casting");
   if(repaired){
    for(int scenario=0;scenario<3;++scenario){
     B*next=construct(c,level);at<B*>(next,0x9c)=level;at<B*>(next,0x98)=info;at<B*>(next,offset(c,L"Region"))=info;
     Str&silent=at<Str>(next,offset(c,L"SpawnSoundString"));if(silent.data){silent.data[0]=0;silent.num=1;}at<B*>(next,offset(c,L"SpawnSound"))=0;
     at<unsigned>(next,at<int>(shadowField,0x4c))&=~at<unsigned>(shadowField,0x70);
     B*nextGraph[4]={info,owner,next,0};at<Arr>(level,0x30)={nextGraph,3,4};
     initialState(next);
     event(next,pb,0,0);Arr&parts=at<Arr>(next,offset(c,L"Emitters"));
     if(scenario==0){
      for(int warm=0;warm<100;++warm)safeTick(tick,next);
      for(int j=0;j<parts.num;++j)if(parts.data[j]){B*pr=field(pec,L"AllParticlesDead");at<unsigned>(parts.data[j],at<int>(pr,0x4c))|=at<unsigned>(pr,0x70);at<int>(parts.data[j],actAt)=0;}
      safeTick(tick,next);check((at<unsigned>(next,delAt)&delMask)!=0,"completed particles auto-destroy");check(at<float>(next,lifeAt)>15,"auto-destroy precedes lifetime fallback");++earlyCases;
     }else{
      if(scenario==1){B*pr=field(pec,L"Disabled");for(int j=0;j<parts.num;++j)if(parts.data[j])at<unsigned>(parts.data[j],at<int>(pr,0x4c))|=at<unsigned>(pr,0x70);}
      else parts.num=0;
      for(int j=0;j<600 && !(at<unsigned>(next,delAt)&delMask);++j)safeTick(tick,next);
      check((at<unsigned>(next,delAt)&delMask)!=0,"disabled or empty emitter lifetime fallback");++fallbackCases;
     }
    }
   }
  }
 }
 fprintf(out,"%s cases=%u child_cases=%u early_cases=%u fallback_cases=%u destroy_calls=%u\n",baseline?"FX_BASELINE_DONE":"FX_FIX_DONE",(unsigned)(sizeof(tests)/sizeof(tests[0])),childCases,earlyCases,fallbackCases,destroyRequests);fclose(out);ExitProcess(0);
}

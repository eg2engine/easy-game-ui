typedef void* (__cdecl* Read)(void*,const wchar_t*,const wchar_t*,unsigned,void*,int,int,int);
extern "C" volatile int region_core_busy;
struct ReadInProgress {
    ReadInProgress(){ ++region_core_busy; }
    ~ReadInProgress(){ --region_core_busy; }
};
extern "C" void* __cdecl region_read_guarded(Read read,const wchar_t* name,const wchar_t* filename,
                                            int x,int y,int progressive,int* failed){
    ReadInProgress busy;
    try { return read(0,name,filename,1,0,x,y,progressive); }
    catch(const wchar_t*) { if(!failed)throw; *failed=1; return 0; }
}

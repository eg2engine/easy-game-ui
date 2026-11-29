// SafeSEH metadata for /NODEFAULTLIB. The builder merges these handlers into
// SEP's existing load configuration, preserving its original security cookie.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
extern "C" {
extern void* __safe_se_handler_table[];
extern BCHAR __safe_se_handler_count;
struct PoolLoadConfig {
    DWORD Size,TimeDateStamp;
    WORD MajorVersion,MinorVersion;
    DWORD GlobalFlagsClear,GlobalFlagsSet,CriticalSectionDefaultTimeout;
    DWORD DeCommitFreeBlockThreshold,DeCommitTotalFreeThreshold,LockPrefixTable;
    DWORD MaximumAllocationSize,VirtualMemoryThreshold,ProcessHeapFlags,ProcessAffinityMask;
    WORD CSDVersion,Reserved1;
    DWORD EditList;
    void* SecurityCookie;
    void** SEHandlerTable;
    DWORD SEHandlerCount;
};
extern const PoolLoadConfig _load_config_used={sizeof(PoolLoadConfig),0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,nullptr,__safe_se_handler_table,(DWORD)&__safe_se_handler_count};
}

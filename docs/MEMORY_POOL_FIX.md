# V3.1 内存池申请释放修复

2026-11-23。用户确认报错电脑已完整退回 V3，本次从 V3 继续检查；V4～V7 的锁屏方案保持停止采用。交付目录为 `D:/ChatGPT/BUG/更新文件/V3.1-内存池申请释放修复`，不自动部署。

## 报错范围

当天 7:13、18:57 两张截图是在字体贴图延迟加载时，`FArray::Realloc` 请求 8388608 字节失败；14:59 截图在视口销毁期间出现 25062×4 字节重分配失败，随后记录 Engine 访问违例。当天没有配套 DMP 或完整运行日志，不能证明三次现场事件都由下面的并发缺陷触发，也不能从截图认定具体资源泄漏。

分配器位于匹配原版 `SEP.exe`，不是 `Core.dll` 内部。`Core.dll::FArray::Realloc`（RVA `0x5C0A0`）调用 `GMalloc` 虚表的 Realloc。SEP 初始化向 `appInit` 传入本程序的分配器对象；本版只修补这个 EXE，图形 DLL 和技能包保持 V3。

## 已确认的缺陷和修复

### 共享链表的释放与重分配未同步

`SEP.exe::FMallocWindows::Malloc` 从 RVA `0x5B50` 开始，在 `0x5B7D..0x5B87` 对 `this+0x20684` 的原临界区加锁。Realloc（`0x5DE0`）和 Free（`0x5F70`）没有相同的外层保护，却会读取或更新同一份池表、空闲块链表、Taken 和页统计。移动式 Realloc 中的一次 Malloc 加锁不能覆盖它之后的复制和 Free，也不能保护原地修改。

在真实原版机器码中控制线程交错：线程 A 执行到 Free 的 `0x5FF9`，读出 FirstFree 后暂停；线程 B 释放同一池的另一块；恢复 A 后，其旧值覆盖 B 的链表更新。原版得到 `returned_A=1 returned_B=0`，已释放的 B 无法再从空闲链表找到。另一个持锁测试证实原版 Free 和同类原地 Realloc 可以越过 Malloc 使用的锁。

V3.1 在 Free/Realloc 的函数入口加入包装，使用同一个原临界区覆盖整个操作。原 Malloc 及嵌套 Free 递归进入 Windows 临界区；不更换分配算法、尺寸类别或池元数据结构。`__try/__finally` 在正常返回和异常传播时释放锁，异常继续传给原调用者。原池在 Taken 为零时释放的规则保留，不清空仍有存活对象的池。

### 大块原地调整的统计不平衡

大块原地 Realloc 在 `0x5E9C..0x5EAF` 修改 PoolInfo.Bytes，却没有更新 MemoryUsed。原版申请 100000 字节、原地缩到 90000、释放后，OS 页计数已归零，MemoryUsed 仍为 10000；随机工作负载会积累更大的虚假统计。此项是统计错误，不把它称为真实物理内存泄漏。

V3.1 在同一锁内记录大块旧 Bytes，仅在原 Realloc 返回相同地址时同步修正 MemoryUsed 和峰值。移动、零长度释放和小尺寸类别保留原计数方法。原版边界测试后的 used=10003，最终修复版及并发工作负载结束后 live/os/used 均为零。

这里的 os=0 指测试分配器追踪的池页已释放，不等于整个进程用量为零。原分配器按地址分组保留的间接元数据页仍沿用原生命周期；分组表最多 256 项、每项按需申请 8192 字节，是有上限的元数据保留，不能与任意上层对象泄漏混为一谈。

## 资源路径检查和失败诊断

已核对 FArray、TLazyArray、FStaticTexture、D3D9 纹理缓存、FSkinVertexStream 的相关原生代码。TLazyArray.Unload 会通过 Empty 释放数据，FStaticTexture.UnloadRawTextureData 保留编辑器和动态纹理条件；GetStreamData 本身会复制数据或调用蒙皮回调，不能仅凭它在异常展开历史中的位置认定其内部泄漏。截图的两个请求大小未显示明显乘法溢出。当前未证明有某处资源遗漏最终释放，因此不改这些资源的所有权，不在任意帧强制清理字体、纹理或蒙皮数据。

原 VirtualAlloc 失败入口增加日志，不吞掉失败、不返回伪造的成功。`Bin/MemoryPool.log` 带 `V3.1`，记录请求字节、Windows 错误码、池 OS/used/live 统计、空闲虚拟地址总量及最大连续空闲区、可用虚拟内存及物理内存。正常路径不定期扫描或写日志，不新增等待循环。该日志只覆盖到达原分配失败处理的事件，不能保证记录任意堆损坏或更早的访问违例。

仍保留原 EXE 的地址空间和固定映射属性，不通过修改 LAA 标志扩展地址空间。即使并发缺陷被修复，其他资源增长或地址空间不足仍可能让正常大小的分配失败。

## 最终产物验证

- 从匹配的原始 SEP 构建；Core、Engine、WinDrv 不变；D3D9Drv.dll 和 Sephiroth.spg 与 V3 整文件相同。
- Windows 将最终 EXE 作为图像载入私有 UCC 进程，不执行其入口和启动器初始化。原生分配器依赖的实际导入被解析，测试调用原 Malloc/Realloc/Free 及最终包装；线程调度和异常注入仅在此私有进程进行。
- 原版复现两个空闲块只保留一个，最终版保留两个；持锁时排除并发 Free 和原地 Realloc。
- 101 次注入异常正常传播，锁全部释放；增长异常保留原块数据。
- 23 种大小组成 529 对 Malloc/Realloc/Free 边界检查，包括 0、32768/32769、100248 和 8388608；完整保留区域逐字节核对。
- 保留一个存活小块，200 次 8 MB 分配释放后 OS 页用量每次回到原水平，存活块内容正确。
- 四线程共 80000 次随机操作及数据核对通过，结束时 live=0、os=0、used=0。
- 最终原生探针共 3163 项检查；实际 PE 的 7 项 ABI/诊断跳转模拟通过。
- 独立 Windows 进程加载器验证了最终新增的系统/现有 CRT 导入。在游戏入口之前停止；仅测试副本的管理员 manifest 改为 asInvoker，交付文件保留原 manifest。
- 原 SafeSEH 条目和安全 cookie 保留，增加包装需要的处理程序；异常作用域表保持只读，导入地址放到独立可写页。构建器检查没有原分支落入被覆盖指令中间。EXE 不含额外应用 DLL 导入；现有 MSVCR90.dll 与 Windows 系统库仍负责运行时。

原生测试日志：`.bug-work/MemoryV3/candidate-native-final.txt`；反例：`baseline-native-final.txt`；加载器：`loader-verification-final.txt`；关卡：`gate-verification.json`；源码：`tools/memory_pool/PoolLock.cpp`；构建器：`tools/build_memory_pool_fix.py`。

SafeSEH 元数据处理参考 [Microsoft /SAFESEH 文档](https://learn.microsoft.com/en-us/cpp/build/reference/safeseh-image-has-safe-exception-handlers)。本次结论以本地最终二进制检查及原生对照为准，没有套用其他客户端版本的偏移。

## 安装和现场验收

更新包累计包含 SEP.exe、V3 D3D9Drv.dll、V3 Sephiroth.spg。完整 V3 用户实际新增替换的文件只有 SEP.exe。先用包内 Verify-MemoryPoolInstall.ps1 检查 Core/Engine/WinDrv 及 V3 配套文件，关闭游戏并备份，再安装；不混用 V4～V7。还原备份的原 SEP 即可撤回本次分配器修复。

以上是原生受控复现与修复验证，不是故障电脑 8～10 小时游戏验收。未验证启动器自动登录、真实投射物/文字显示、长期联网、多开性能或现场三次报错消失。实际失败若仍出现，需要本次 MemoryPool.log、对应完整客户端日志和 DMP，继续区分地址空间耗尽、上层持有及内存破坏。

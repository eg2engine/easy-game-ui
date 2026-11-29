# V3.2 客户端修复基线

V3.2 累计包含下表中的修复。V4～V8.3 的锁屏和登录启动试验已停止采用。

| 版本 | 修复 | 交付文件 |
| --- | --- | --- |
| V1 | `ReadPixels` 遇到设备暂时丢失时退出本次读取，并释放后台缓冲引用。 | `Bin/D3D9Drv.dll` |
| V2 | 创建设备前，首选适配器 `GetDeviceCaps` 失败时尝试其余已枚举适配器。 | `Bin/D3D9Drv.dll` |
| V3 | 发射二级技能效果时，先核实目标仍在当前关卡，再读取目标字段。 | `Bin/Sephiroth.spg` |
| V3.1 | 修复内存池的 Free/Realloc 同步、大块原地重分配统计和分配失败诊断。 | `Bin/SEP.exe` |
| V3.2 | 为 47 类技能效果补充结束回收、寿命和直接子对象清理。 | `Bin/Sephiroth.spg` 及六个技能效果包 |

9 个交付文件的大小与 SHA-256 见 [V3.2 文件清单](CLIENT_FIX_V3_2.manifest.json)。成品位于 BUG 工作区的 `更新文件/V3.2-技能效果释放修复/Bin`。从 V8 系列安装回退时，还需恢复匹配原版的 `Engine.dll`、`WinDrv.dll` 和 `Sephiroth.dll`。

## 构建与验证

使用对应原始客户端和 SDK，在隔离输出目录处理文件。保留的 V3.2 工作资料位于 BUG 工作区的 `.bug-work`。构建与探针使用这些已核对的输入，不从客户端运行目录读取在线状态。

- D3D9 依次用 V1 构建器的 `--source` 原版 DLL、`--output` 和 `--report` 生成 V1，再把 V1 DLL 作为 V2 构建器的 `--source`，用 `--output` 和 `--manifest` 生成 V2。Python 依赖 `pefile`、`capstone` 和 `keystone-engine`。两项机器码回归使用 `--source` 原版 DLL、`--candidate` V2 DLL 和 `--report`，依赖 `unicorn`。[V1 构建器](../tools/d3d9_fix/build_renderer_fix.py) · [V2 构建器](../tools/d3d9_fix/build_adapter_fallback.py) · [像素读取回归](../tests/test_d3d9_readpixels.py) · [适配器回归](../tests/test_d3d9_adapter_fallback.py)
- `SEP.exe` 在 MSVC x86 环境中从隔离目录执行 `build_pool.cmd`，用生成的 `PoolLock.pe` 和匹配的原版 `SEP.exe` 生成补丁。[内存池说明](MEMORY_POOL_FIX.md) · [构建器](../tools/build_memory_pool_fix.py)
- `Sephiroth.spg` 先应用 V3 目标保护。V3 构建器的 `--source` 为原版 `Sephiroth.spg`，`--donor` 为 `.bug-work/V3/sdk/Bin/V3Patch.u`，`--codec` 为 `.bug-work/V3/resource-codec.json`，用 `--output` 和 `--plain-output` 分别输出加密和明文包。V3.2 构建使用 `.bug-work/V3/candidate/Sephiroth.u`、`.bug-work/SkillFxAudit` 的包索引和明文数据，以及 `.bug-work/SkillFxFix/sdk/Bin/FxCleanupDonor.u` 中的已编译清理方法。[V3 构建器](../tools/build_second_skill_target_fix.py) · [V3.2 效果回收](SKILL_EFFECT_LIFECYCLE_FIX.md)

现有验证覆盖原生受控调用、资源解码对照和 UCC 加载。长时间联网游戏、真实画面及完整内存回收仍以实机结果为准。

# 技能效果对象释放修复

2026-11-23。已实现此前检查列出的 47 类生命周期修复，交付为 `更新文件/V3.2-技能效果释放修复` 及同名 ZIP。这是基于 V3、原样携带 V3.1 内存池候选的累计候选；原始和运行客户端均未自动替换。

## 行为变化

17 类一次性粒子效果设置 `AutoDestroy=True`，在子粒子结束时由原生引擎回收；另设 30 秒寿命兜底，覆盖空粒子、全部禁用或没有触发正常结束的实例。

30 类 `MagicSplash` 范围技能容器不再无限期存在。通常保留 10 秒；`MonsterFx.BlackBlastFx` 的子粒子配置周期较长，保留 31.1 秒。期限取配置子效果的最大初始延迟、粒子寿命、初始发射填充时间及余量，与最低保留时间比较后确定。原本无限期的子效果现在随容器结束；真实画面时长仍需实机验收。

`MagicSplash.Destroyed` 保留原来的显式 `Drop` / `Explosion` 清理，并扫描直接拥有的 Actor，覆盖未登记数组、部分生成失败和子类数组清理遗漏。旧引擎的 `ChildActors` 枚举可包含自身，因此条件明确要求 `Drop != Self`、`Drop.Owner == Self`、对象尚未删除，避免递归销毁自身和触碰无关对象。清理结束后置空显式引用。

## 修改范围

| 包 | 修改 |
| --- | --- |
| ActiveFx | 13 类默认值 |
| BlueFx | 1 类默认值 |
| MonsterFx | 26 类默认值 |
| RedFx | 2 类默认值 |
| SpecialFx | 1 类默认值 |
| TransFx | 4 类默认值 |
| Sephiroth | `MagicSplash.Destroyed` 字节码及对应 ScriptText |

完整 47 类参数见 [lifecycle_policy.json](../tools/skill_fx/lifecycle_policy.json)。正式 `.uc` 源码同步到各包 `Classes`，构建入口为 [build_skill_fx_fix.py](../tools/build_skill_fx_fix.py)。共享清理方法源码另存于 [MagicSplash.Destroyed.uc](../tools/skill_fx/MagicSplash.Destroyed.uc)。

包通过对已审基线进行有限编辑构建，不重编译整套游戏包。共享方法来自实际 UCC 编译的隔离派生类，重映射到原包既有引用；没有增加字段、局部变量、函数签名或原生反射布局。缺少 `AutoDestroy` 属性名的包仅在名称表尾部追加该名字，既有名称和对象索引不重新编号，导入表、GUID 保持。

47 个类默认值及上述两个导出之外，7 包中的 10866 个导出序列与各自基线逐字节一致，包含粒子、模型和材质数据。`ClientController.SpawnFireEffect` 与 V3 的字节码相同。`SEP.exe` 与 `D3D9Drv.dll` 从 V3.1 原样携带，不重复计算此前内存池或图形修复的测试成果。未恢复 V4～V7 锁屏试验，也没有新增交付辅助 DLL。

## 验证

实际配套 Core / Engine / Sephiroth DLL、候选脚本包在私有进程中执行，测试源为 [skill_fx_lifecycle_probe.cpp](../tests/skill_fx_lifecycle_probe.cpp)。私有关卡设置了正常的开始游戏和 Actor 脚本状态；音效、阴影、相机/画质查询及统计环境使用受控替身。销毁路径运行真正的 `ULevel::DestroyActor`、脚本 `Destroyed` 和原生后处理，测试封装只计数后转交原函数，没有代替原生标记删除。

- 原版对照 49 组：47 类在 600 次更新后仍不结束；火球爆炸、Thrust 施法两个有限寿命对照正常结束。
- 修复版正常及对照 49 组：47 类全部在期限内销毁，两个既有有限寿命对照仍分别在 5、10 次更新结束。
- 子对象清理 90 组：30 容器分别测试完整显式引用、单侧引用、完全未登记的直接子 Actor，验证子对象删除、显式引用清空、无关对象保留。
- 粒子结束自动回收 17 组：推进初始延迟后模拟子粒子完成，验证早于寿命兜底回收。此项不作为真实渲染进度验证。
- 禁用和空粒子兜底 34 组：全部正常回收。

修复版合计 190 组场景，实际原生销毁调用 370 次。7 包均经该客户端实际 ResourceConv 解码后与预期明文整文件一致，并通过实际 UCC 加载/导出检查。

验证入口：[verify_skill_fx_fix.py](../tests/verify_skill_fx_fix.py)。固定过程及结果位于 `D:/ChatGPT/BUG/.bug-work/SkillFxFix`，关键文件为 `verification.json`、`build-manifest.json`、`baseline-native.tsv`、`fx-fix-native.tsv`、`delivery.json`。

没有进行真实联网战斗、完整 GC / GPU 回收计数、音频视觉验收或长期工作集测量；190 组受控结果不代表这些实机项目已经通过。此前检查中另列的未确认风险不计入本次 47 类修复数量。

## 更新与回退

退出游戏和启动器后，备份目标 `Bin` 中同名 9 文件，再将交付包 `Bin` 中 9 文件整组替换。按包内 `Verify-SkillFxInstall.ps1 -ClientBin "目标Bin完整路径"` 进行只读哈希核对。回退时整组恢复原备份；不能只替换 `Sephiroth.spg` 或混用其他工程的同名资源包。详细步骤和配套原生模块哈希见交付目录的 `更新说明.txt` 与 `manifest.json`。

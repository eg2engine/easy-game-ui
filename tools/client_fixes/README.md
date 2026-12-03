# EGClient 累计修复代码

## 从 V3.14 生成 V3.15 的弓手脚本包

使用 Python 3.9 或更新版本。输入为本项目 V3.14 的 `Bin/SephirothUI.spg`，并使用对应客户端的本地 `resource-codec.json`。输出路径应位于构建目录，并且文件尚不存在。

```powershell
py -3 -B tools/client_fixes/build_bow_v315.py --input 'path/to/V3.14/Bin/SephirothUI.spg' --codec 'path/to/resource-codec.json' --output 'path/to/output/SephirothUI.spg'
```

生成器会核对 V3.14 输入、三个函数的原始字节码和 V3.15 输出的 SHA-256。生成结果与已经交付的 V3.15 脚本包一致。运行文件清单见 [V3.15 文件清单](../../docs/CLIENT_FIX_V3_15.manifest.json)。

## 累计修复

仓库中的角色、附魔、宠物及界面脚本已合入交付包中可对应到项目源码的修复。原生 DLL 和其余已编译脚本的修复通过各版本的构建器实施。

- [V3.3 至 V3.9 的实现与输入](legacy/V3.3-V3.9.md)
- [V3.10 至 V3.14 的实现与输入](legacy/构建入口-V3.10至V3.14.md)
- [V3.5 引擎阴影脚本改动](legacy/visibility-fix-v35/shadows/unrealscript.patch)
- [累计修复与待确认问题](../../docs/CLIENT_FIX_V3_15.md)

历版工具记录了各自的输入和版本依赖。重建相应版本需要匹配的基础客户端、SDK 和该版本所用的构建依赖。此处已核对 V3.15 生成器的交付哈希，历史版本的重建和实机验证以对应记录为准。

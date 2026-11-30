---
name: thesis-refiner
description: Refine empirical theses through evidence tracing, concise revision, native document checks and grounded NotebookLM review; derive requested defense slides, scripts and audio from verified manuscript versions.
metadata:
  display_name: 论文精炼助手
  aliases: [论文精炼助手, 论文精选助手]
  version: "2026.11.02-herdr.1"
---

# 论文精炼助手

## NLM 联网最高优先级：专属路线硬前提

任何 NLM 联网操作必须满足用户指定的专属代理路线。调用前核对固定政策和实际路线，
执行器发送前再次核验。安装或恢复[客户端全局 hook](references/nlm-network-hook.md)
需要用户对此操作的单独授权；升级技能、恢复会话或发现客户端版本差异时均不得自动安装或恢复，用户已撤销全局 hook 时严禁自动重装并保持原配置不动。
政策缺失、代理或节点不符、路线证据不足一律禁止调用，不得直连或回退其他节点。
本机实际路线从安装时固定的私有政策读取；任务不能自行选择替代政策。
HTTP 200、端口可连和历史成功均不代替此条件。此要求优先于以下可选工具选择。

普通本地读写、离线测试、回执汇总和协作通知无需 NLM 登记；文件名、注释、
报告正文或合成测试字符串提及 NLM，不构成 NLM 联网。只有明确 NLM 目标、
SDK／CLI 或执行包装进入专属入口与路线检查；测试若真正调用 NLM 仍受约束。
[精确离线入口登记](references/nlm-network-hook-append.md)保留旧任务兼容，
不是普通离线工作的前置条件，不用逐任务白名单掩盖范围误判。
分类采用有界源码解析，不能证明任意程序绝无网络副作用；安装与实际客户端
加载、普通执行放行、NLM 拦截须分别验证。

目标是忠实原稿语气、证据可追溯、可提交的论文；修改数量不是质量指标。

先读任务检查点，复用已验收结果、原稿风格样本和原参与者。
实际研究按[双循环与证据契约](references/dual-loop-workflow.md)推进：
循环A核数据、模型及论断，循环B核Word/PDF、来源审阅和本地裁决。
两者按真实问题交叉，不为工具维护重做已完成审轮。

## 按任务加载

- 多agent分工和原稿文风：读[分工与忠实审阅](references/voice-and-collaboration.md)。
- 各章独占cmux workspace、内嵌Herdr团队、senior supervisor统稿：读
  [分层章节工作流](references/chapter-teams.md)。四种合作模式与五条
  协作规则引用已绑定MAC的共同契约，纯cmux论文任务仍支持。
- 传输由已绑定的multi-agent-collaboration维护：新任务先读其
  `references/collaboration-profiles.md`；Herdr使用其轻量入口，cmux使用原传输。
- 既有任务或cmux专门恢复：按需读[原版完整流程](references/cmux-legacy-entry.md)，
  旧controller、回执和已授权continuing登记不迁移。
- NLM阶段：[完整审查与额度](references/nlm-review-and-budget.md)。
- 新任务可选 [有界 SDK 入口与依赖绑定](references/nlm-sdk-adapter.md)；仅已确认来源和持久会话，保留原账号队列与预算，不切换同名 MCP 或在途控制器。
  任一新SDK入口须沿领域NLM路线门槛：不能只核代理端口；prepare和发送前核实际监听进程、固定路线及连接所用节点，缺证据在发送前拒绝。本机节点与凭据只写私有任务绑定。
  所有 NLM 网络请求均须经过绑定入口的专属路线核验；仅在用户单独授权并启用[客户端 hook](references/nlm-network-hook.md)时，才由客户端固定政策与哈希拒绝未绑定的网络入口（未获授权或用户已撤销全局 hook 时严禁自动安装或重装）。读取技能或安装文件不等于客户端已加载 hook。
  若任务已绑定有界执行扩展，继续其240秒总期限、90秒无进展规则及原预算；
  不把超时当服务端取消，也不重复询问已有作废许可。
- Word原生检查使用已绑定的officecli-word-revision；保留引文域、
  修订、公式、表格与图像，实际保存重开及PDF检查分别留证。
- 故障与接管：读[协作与恢复](references/collaboration-and-recovery.md)。
- 跨章统稿：[证据复用与总稿绑定](references/evidence-reuse-and-integration.md)。
- 空间复现与普查溯源：选读[空间复现审计技能](skills/spatial-reproduction-audit/SKILL.md)与[人口普查来源追溯技能](skills/census-source-trace/SKILL.md)；项目绑定留在包外，离线校验与实际重放沿原分析脚本及授权。
- 交付链接：[交付清单](references/delivery-manifest.md)。
- PPT：[制作与审校](references/ppt-production-and-review.md)；
  音频：[音频概览与验收](references/nlm-audio-overview.md)。

## 完成口径

找到来源、数值相容、完整模型重估分别报告；建议、拟采纳、实际写入和
最终核收分别计数。科学partial、翻译保留及来源缺口不得改名为PASS。
正式终验仍须最终Word/Zotero、格式和真实PDF检查，以及绑定流程要求的
同一冻结PDF连续两轮完整审查。获准的有限交付明确报告未满足项。
NLM回答是待核证据，HTTP200、上传READY、退出码0及同事DONE均不等于验收。

通用协作契约只在MAC维护。本skill不复制发送器、身份库或hook。
全局hook已安装不代表当前任务入组；原工具授权持续有效。
JEV仅在另行评测通过的排序/分流任务中采用，不增加当前论文收尾依赖。

可执行入口保留：`scripts/workflow.py`的inventory/audit-chain/affected/acceptance，
`scripts/delivery_audit.py`及既有adapter。新版skill不更改其科学验收逻辑。

# music-digest

[English](README.md) | 中文

<p>
  <img alt="版本 0.2.4" src="https://img.shields.io/badge/version-0.2.4-d97757?style=flat-square">
  <a href="https://github.com/fannshinnmiinndexi-hub/music-digest/actions/workflows/selftest.yml"><img alt="自测" src="https://github.com/fannshinnmiinndexi-hub/music-digest/actions/workflows/selftest.yml/badge.svg"></a>
  <img alt="Windows、Linux、macOS" src="https://img.shields.io/badge/self--test-Windows%20%7C%20Linux%20%7C%20macOS-3b82c4?style=flat-square">
  <img alt="Python 3.11 和 3.12" src="https://img.shields.io/badge/Python-3.11%20%7C%203.12-3a9f6b?style=flat-square">
  <a href="https://claude.com/claude-code"><img alt="用 Claude Code 构建" src="https://img.shields.io/badge/built%20with-Claude%20Code-d97757?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT 许可" src="https://img.shields.io/badge/license-MIT-7a7870?style=flat-square"></a>
</p>

<img alt="一次拆解的流程：1 把歌曲分离成六条分轨；2 测量速度、小节、段落、调性与和弦；3 把确定的和弦写进轨道，给不确定的出一张选项卡片；4 在 checker 里用耳朵核对并选择，一轮接一轮，直到每个和弦都确认；5 产出分析：罗马数字级数、借用和弦、转调和可以偷师的手法" src="docs/images/how-it-works.svg">

版本 0.2.4（2026-11-06）。自测在 Windows、Linux 和 macOS 上通过；真实歌曲只在 Windows 上拆解过。见 `tests/tested-on.md`。

**music-digest** 用来拆解一首歌的和弦写法，供学习使用。给它一个歌曲文件：它把歌分离成六条分轨（stems），从分轨和公开的和弦谱中测量速度、小节、段落、调性与和弦，然后产出两样东西：一份分析文件（调性和速度、带罗马数字级数的和弦图、借用和弦、副属和弦、转调、「可以偷师」的手法、来源），以及一条给 **checker** 用的轨道。checker 是一个小播放器，你可以在里面听各条分轨、跟着和弦走，并用耳朵在测量出的几个选项中做选择。拆解一轮一轮进行，直到你确认了每一个和弦。只管和弦：不涉及旋律、歌词、编曲或作曲。

**包含什么：**`guide.md` 是 skill 遵循的方法。`format.md` 是拆解结果唯一固定的数据格式（轨道、和弦排列、选择、分轨音频），以及 checker 至少要做到的事。`tools/` 里是测量脚本：`beat_grid.py` 拟合速度网格；`bar_report.py` 报告每个小节的分轨音量、低音音符和色度（还有每条分轨的能量占比和响度指纹）；`make_track.py` 把按小节写的和弦谱转成第一轮的轨道；`chord_options.py` 和 `score_candidates.py` 在不确定的位置给候选和弦排序；`cards.py` 执行出卡规则（在哪里、什么时候、哪些候选）；`romans.py` 根据调性写出罗马数字级数；`measure_voicings.py` 测量声部连接的钢琴和弦排列；`chordtones.js` 把和弦符号转成音符。`tests/` 里有 `selftest.py`（用一首答案已知的假歌测试每个工具；不需要真实音频，也不需要 demucs）和 `check_format.py`（按 `format.md` 检查一次拆解的文件）；`tests/tested-on.md` 记录每一次测试。分轨分离由 demucs 完成，格式转换由 ffmpeg 完成。

上层是**两个 skill**。`/localize-music-digest` 负责配置一台电脑：找到已经装好所需包的 Python（或安装缺少的包），接上一个能读这个格式的 checker（或者搭一个最简单的），询问分析结果放在哪里，然后写入配置。配置放在任何项目之外的一个文件夹里：用户主目录下的 `.music-digest`（例如 `C:\Users\<name>\.music-digest`）；歌曲文件、应用和 Python 环境都不会放进去。要换一个文件夹，把环境变量 `MUSIC_DIGEST_HOME` 设为它的路径。`/music-digest` 分两步完成一次拆解：先**分离**，再**分析和弦**。它作为一个分支（fork）和对话并行运行，在一个用完即删的临时文件夹里工作，完成后回来汇报；选完卡片后再运行一次。

## 要求
- **一个 Python 3.11 或 3.12（x64），装有 torch（CPU 版）、demucs、librosa、soundfile 和 scipy**，以及 PATH 中可用的 **ffmpeg** 和 **node**。自测在 Windows、Linux 和 macOS 上用 3.11 和 3.12 都通过；完整的拆解只在 Windows 上跑过。
- **一个能分支运行 skill、能运行命令、能读写文件的 Agent**（Claude Code）。
- **一个能读 `format.md` 的 checker**：可以是你已有的应用，也可以是 `/localize-music-digest` 搭建的简单版本。

## 安装
把这个文件夹固定放在一个地方，然后让 Agent 能看到这两个 skill：把 `skills/music-digest` 和 `skills/localize-music-digest` 链接或复制到该 Agent 的 skills 文件夹。skill 通过这个文件夹找到工具、方法和格式，所以安装后不要移动它。然后运行 `/localize-music-digest`。文件夹或 checker 的位置变了，就再运行一次。想先在新电脑上检查工具，用装好包的那个 Python 运行 `tests/selftest.py`。

## 更新记录
- 0.2.4（2026-11-06）：《残響散歌》剩下的发现。`cards.py` 不再给段落内部的 riff 或乐句重复出卡（同一个和弦在 1、2、4 或 8 小节后、小节内同一位置再次出现），并打印每个重复沿用的是之前哪一次选择；在《残響散歌》上，这省掉了第一轮手动去掉的 36 个和弦。`romans.py` 给副导和弦写出功能（B 调里 Fdim = `♯iv°(vii°/V)`，Fm7b5 = `♯ivø7(viiø7/V)`），持续低音上的和弦写成「和弦/低音」（B 调里 F#/G# = `V/VI`，D 调里 G/A = `IV/V`），这是用户的选择，取代了原来读成十一和弦的写法。选择的键名：`check_format.py` 和 checker 的 `Math.round` 一样把 .5 向上取整（Python 的 `round()` 把 792.5 取成 792，漏掉了两个选择）；`format.md` 和方法文档都写明了这一点。
- 0.2.3（2026-11-06）：来自对《残響散歌》（Aimer）的拆解。`cards.py` 在八分音符网格上比较段落的各次出现，而不是按整拍：落在反拍上的提前和弦会在 x.5 前后差几毫秒，取整后落在不同的拍上，于是 V2 的 riff 看起来和 V1 不一样（发现 10 处差异，3 处是真的）。`romans.py` 按功能拼写，而不是照抄和弦谱的字母：斜杠低音按它与根音的音程写（B 调里 D#/G = `III/♯V(V/vi)`，而不是 `III/♭VI`）；降级音上的减和弦或半减和弦写成下方的升级音（B 调里 Fdim = `♯iv°`，而不是 `♭v°`）；没加括号的变化七和弦保留功能（D#7b9 = `III7b9(V7/vi)`）。自测检查了新的级数写法。
- 0.2.2（2026-10-30）：显示的行跟着乐句走（每个段落另起一行，每行 4 小节，短尾巴并入前一行；其他长度用和弦谱里的 `rows`），因为 This game 的行是从句中断开的。`chordtones.js` 把强力和弦（`C#5`）读成根音加五音，没有三音（之前弹成了大三和弦）。和弦正好从小节线开始时，`cards.py` 打印的卡片小节号少了一（和弦时间取整到毫秒；This game 的 205 个标记里有 83 个受影响）。级数写法跟随用户自己的和弦书：按字母数级（C 调里 G# 写 ♯V，不写 ♭VI）；转位写成「和弦/低音级数」（`I/VII`、`III/V`）而不是数字标记；副属和弦写成它自己的级数，功能放在括号里（`II(V/V)`、`II/♯IV(V/V)`，带 add9 或变化七音时也一样：`IIadd9(V/V)`、`III7(b9)(V7/vi)`）；checker 只给括号里的功能上色。自测检查了分行、强力和弦和级数。
- 0.2.1（2026-10-25）：处理 0.2.0 拆解 LOVE 2000 时留下的 14 个发现。新工具：`make_track.py`（按小节的和弦谱 → 轨道）、`cards.py`（出卡规则；变体必须胜过这首歌自身的增益中位数，于是 LOVE 2000 的卡片从 67 张以 maj7 为主的卡减到 22 张）、`romans.py`（根据调性写级数，0.2.2 之前转位用数字标记）。`chord_options.py` 写明了输出格式，并且总会包含和弦谱上的和弦；`bar_report.py` 打印分轨能量占比并写出 `env`。方法文档：ChordWiki 和 U-FRET 的歌手页面、会拦截抓取的页面、riff、N.C. 空拍、重复段落里「不同」指什么、从分支中执行检查点 A。格式：`stemsFrom`，转位的数字标记。
- 0.2.0（2026-10-25）：适用于任何电脑。拆解格式现在放在插件里（`format.md`），并附有 checker 的最低要求；localize 接上已有的 checker 或搭一个最简单的；分轨由 demucs 完成（或用用户自己的分轨），不再需要分离软件；配置键 `db`、`assets`、`checker` 取代了 `chordFollower` 和 `trackSeparator`。每个和弦都用耳朵确认后，拆解才结束；去掉了可演奏的「偷师」练习。方法文档里加了新的经验。测试：`tests/selftest.py`、`tests/check_format.py`、`tests/tested-on.md`，以及在 Windows、Linux 和 macOS 上运行自测的 GitHub 工作流。自测发现了 `beat_grid` 掉到半速的原因；现在速度范围取自各来源的 BPM ±15%，范围很窄时也不会再崩溃。
- 0.1.0（2026-10-25）：第一版，来自 claude.ai 上的「music-digest」Project。只管和弦；主目录只放配置；修正了 `chord_options`、`score_candidates` 和 `measure_voicings` 的泛音问题（它们用低音去除泛音，结果抹掉了真实的和弦音）；非英文文件名使用 UTF-8 输出；半速规则；更严格的 maj7/add9 选项卡片；U-FRET 的 `ufret_chord_datas`。

分轨分离使用 [Demucs](https://github.com/facebookresearch/demucs)。

## 许可

MIT，见 `LICENSE`。

# 一二布布升级版 · 能动起来（Arena 版）

1920×1080 / 30fps / 75.0s 的原创甜蜜日常短片，全部美术与动作由本仓库的程序化骨架生成。

| 交付物 | 位置 |
|---|---|
| 剧本 | [`docs/01_script.md`](docs/01_script.md) |
| 分镜表（含通用表演层与渲染管线） | [`docs/02_storyboard.md`](docs/02_storyboard.md) |
| 台词表（原创台词 + 音色 + 时间码） | [`docs/03_dialogue.md`](docs/03_dialogue.md) |
| 自检报告（实测规格 / 动作清单 / 身份自检 / 已知限制） | [`docs/04_selfcheck.md`](docs/04_selfcheck.md) |
| 关键帧表（每 2 秒一格） | [`docs/keyframes_contact_sheet.jpg`](docs/keyframes_contact_sheet.jpg) |
| 身份自检表（首帧 + 每场一帧） | [`docs/identity_check.jpg`](docs/identity_check.jpg) |

成片与以上文档同时放在 Google Drive 文件夹「一二布布升级版-能动起来-Arena版」。

## 六幕

1. **晨光小屋** 伸懒腰 → 跳下床 → 揉眼睛 → 拉窗帘阳光
2. **厨房草莓蛋糕** 踮脚放草莓 → 端盘转圈 → 奶油沾脸相视大笑
3. **花园吹泡泡** 追跑跳 → 跳跃拍泡泡 → 转圈 → 泡泡破成星星
4. **小溪纸船** 蹲下放船 → 挥手送别 → 水花溅起躲闪 → 相视大笑
5. **傍晚小山坡** 牵手爬坡 → 小幅滚坡 → 躺下看晚霞
6. **星空帐篷** 数星星 → 指星星 → 靠肩打哈欠 → 依偎着淡出到标题卡

## 源码结构

```
scripts/
  palette.py   身份色 + 场景色（从参考图采样）
  draw.py      超采样渲染器（多边形 / soft / glow / sprite）与缓动
  rig.py       角色骨架：两段 IK 四肢、五官、耳朵弹簧、嘴形
  anim.py      动作层：走 / 跑 / 跳 / 蹲 / 转 / 倾斜 / 挥手 / 握手
  bgkit.py     背景与道具（平涂 + 深棕描边）
  scenes.py    6 个场景 + 运镜 + 标题卡（场景的唯一真源）
  script.py    镜头表 / 台词 / 音色 / 时长
  audio.py     Kokoro TTS + 原创八音盒 BGM + 混音 + timings.json
  render.py    逐帧渲染 → out/frames → ffmpeg 编码
  contact_sheet.py  生成关键帧表
```

## 复现

```bash
python scripts/audio.py out/audio          # 生成对白 + BGM + timings
python scripts/render.py frames 0 2250 3   # 逐帧渲染（out/frames）
python scripts/render.py encode            # 编码 out/yiyi_bubu_upgrade.mp4
python scripts/contact_sheet.py 2 5        # 关键帧表
```

依赖：Python 3.11、numpy、pillow、imageio-ffmpeg、kokoro-onnx、misaki、soundfile（CJK 字体仅用于标题卡）。

> 台词为原创撰写；配音使用本地 Kokoro 神经 TTS 双音色，不含任何真人声音克隆。

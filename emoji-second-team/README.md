# 新IP单人表情包 · 第二队

粉色长发 + 铜色护目镜 Q 版角色的单人表情包，共三轮，每轮 10 个场景 ×（有字版 / 无字版）。

## 规格
| 项目 | 规格 |
| --- | --- |
| 单张 | 4096×4096 PNG（全部统一） |
| 总预览图 | 4096×2160 PNG，每轮有字版 / 无字版各 1 张 |
| 每轮 | 有字版 10 + 无字版 10 + 总预览 2 + 合集 2 = 24 个文件 |
| 角色占比 | 画面宽度 ≥ 90%，白色贴纸描边，干净浅色背景 |
| 字体 | 霞鹜文楷 Medium（LXGWWenKai-Medium.ttf），底部粉色胶囊标签，不遮脸 |

## 目录
```
ref/reference.jpg        参考图原片
raw/                     1024×1024 生成原图（webp，无损还原后即源图）
scripts/process.py       4K 合成 / 加字 / 总预览
scripts/build.py         按轮次批量出图（ROUNDS 里是场景与文案表）
scripts/rebuild.py       从 raw/ 还原并重建某一轮
PROGRESS.md              进度 + Drive 文件夹 ID
```

## 重建方法
```bash
pip install --break-system-packages pillow
# 字体：LXGWWenKai-Medium.ttf -> /home/user/work/fonts/
python3 scripts/rebuild.py 1   # 出第一轮的 20 张 4K + 2 张总预览
```

## Drive
根目录「新IP单人表情包-第二队」下的子文件夹 ID 见 `PROGRESS.md`。

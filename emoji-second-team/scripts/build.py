#!/usr/bin/env python3
import os, sys, json
sys.path.insert(0, "/home/user/work")
from process import load_square, compose, polish, draw_caption, save, preview_sheet

ROOT = "/home/user/work/out"

ROUNDS = {
 1: [("01", "打招呼", "你好呀"), ("02", "大笑", "哈哈哈"), ("03", "哭哭", "呜呜呜"),
     ("04", "生气", "哼"), ("05", "害羞", "嘿嘿"), ("06", "点赞", "加油"),
     ("07", "打哈欠", "想睡觉"), ("08", "干饭", "好吃"), ("09", "拜托", "求求你"),
     ("10", "晚安", "晚安")],
 2: [("01", "惊讶", "哇"), ("02", "思考", "嗯……"), ("03", "握拳", "冲鸭"),
     ("04", "捂脸", "哎呀"), ("05", "叉腰", "哼哼"), ("06", "撒娇", "抱抱"),
     ("07", "比耶", "耶"), ("08", "跺脚", "气气"), ("09", "睡觉", "呼呼"),
     ("10", "比心", "爱你")],
 3: [("01", "收到礼物", "哇！礼物"), ("02", "偷看", "偷看"), ("03", "看书", "学习"),
     ("04", "跑步", "跑起来"), ("05", "冰淇淋", "好吃"), ("06", "玩水", "夏天"),
     ("07", "堆雪人", "冬天"), ("08", "过生日", "生日快乐"), ("09", "看星星", "好美"),
     ("10", "再见", "明天见")],
}

NAMES = {1: "第一轮", 2: "第二轮", 3: "第三轮"}


def run(r):
    print(f"== round {r}")
    items = ROUNDS[r]
    texdir = f"{ROOT}/{r}/有字版"
    pladir = f"{ROOT}/{r}/无字版"
    tex, pla = [], []
    for idx, name, cap in items:
        src = f"/home/user/work/raw/r{r}_{idx}.png"
        if not os.path.exists(src):
            print("MISSING", src)
            continue
        base = polish(compose(load_square(src)))
        p_t = f"{texdir}/R{r}-{idx}-{name}-有字.png"
        p_p = f"{pladir}/R{r}-{idx}-{name}-无字.png"
        save(base, p_p)
        save(draw_caption(base.copy(), cap), p_t)
        tex.append((p_t, cap)); pla.append((p_p, name))
    if len(tex) == 10:
        preview_sheet(tex, f"{ROOT}/{r}/总预览图/{NAMES[r]}-有字版-总预览图.png",
                      title=f"新IP单人表情包 · 第二队 · {NAMES[r]} · 有字版")
        preview_sheet(pla, f"{ROOT}/{r}/总预览图/{NAMES[r]}-无字版-总预览图.png",
                      title=f"新IP单人表情包 · 第二队 · {NAMES[r]} · 无字版")
        print("previews done")
    print(f"round {r}: {len(tex)} text, {len(pla)} plain")


if __name__ == "__main__":
    run(int(sys.argv[1]))

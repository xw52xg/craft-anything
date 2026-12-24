"""Master script data: shot list, original dialogue, action cues.

All dialogue is original writing for this short -- no existing lyrics,
no borrowed catch-phrases.
"""

FPS = 30
W, H = 1920, 1080
SCENE_DUR = 12.0
TITLE_DUR = 3.0
N_SCENES = 6
TOTAL = SCENE_DUR * N_SCENES + TITLE_DUR  # 75.0 s

SCENES = [
    dict(
        idx=0,
        name="晨光小屋",
        en="Morning room",
        # single slow camera move per shot
        cam=dict(kind="push_in", amount=0.075),
        actions=[
            "一二 伸懒腰(双臂上举+身体拉伸)",
            "一二 跳下床(压扁-拉伸-落地缓冲)",
            "布布 揉眼睛(手在脸旁画小圈)",
            "布布 拉开窗帘(手臂上举+横向拉动)",
            "两人 眨眼/耳朵弹跳/呼吸起伏",
        ],
    ),
    dict(
        idx=1,
        name="厨房草莓蛋糕",
        en="Kitchen cake",
        cam=dict(kind="pan_right", amount=52.0),
        actions=[
            "一二 踮脚(脚跟离地+身体上提)把草莓放到蛋糕顶",
            "布布 双手端盘子+绕圈(整体旋转+轻微倾斜)",
            "奶油沾脸(两位脸颊小白点)+相视大笑(闭眼∩)",
            "眨眼/耳朵弹跳/呼吸起伏",
        ],
    ),
    dict(
        idx=2,
        name="花园吹泡泡",
        en="Garden bubbles",
        cam=dict(kind="push_in", amount=0.06),
        actions=[
            "一二 追泡泡跑跳(交替抬腿+摆臂+腾空)",
            "布布 跳起拍泡泡(下蹲蓄力-弹起-手臂挥拍)",
            "一二 原地转圈(整体旋转+裙摆式摆动)",
            "泡泡破裂→小星星粒子",
            "眨眼/耳朵弹跳/呼吸起伏",
        ],
    ),
    dict(
        idx=3,
        name="小溪纸船",
        en="Paper boat creek",
        cam=dict(kind="truck_left", amount=60.0),
        actions=[
            "两人 蹲下(膝盖弯曲+重心下降)放纸船",
            "一二 站起挥手送别(单臂挥动3次)",
            "水花溅起→两人后仰躲闪(身体后倾+双臂抬起)",
            "两人相视大笑(闭眼∩+身体上下弹跳)",
            "眨眼/耳朵弹跳/呼吸起伏",
        ],
    ),
    dict(
        idx=4,
        name="傍晚小山坡",
        en="Sunset hill",
        cam=dict(kind="tilt_up", amount=40.0),
        actions=[
            "两人 牵手爬坡(交替迈步+牵手手臂真实联动)",
            "两人 小幅滚下草坡(整体翻转+四肢跟随)",
            "两人 躺下看晚霞(身体旋转+耳朵弹性晃动)",
            "眨眼/耳朵弹跳/呼吸起伏",
        ],
    ),
    dict(
        idx=5,
        name="星空帐篷",
        en="Starry tent",
        cam=dict(kind="push_in", amount=0.05),
        actions=[
            "布布 指星星(单臂斜上举+手指方向)",
            "一二 数星星+靠在布布肩上(身体倾斜+头部靠拢)",
            "一二 打哈欠(嘴张大→快速闭合)",
            "两人 拥抱(双臂环绕+双方挤压变形)",
            "淡出到标题卡",
        ],
    ),
]

# Original dialogue.  start = cue time inside the scene (seconds).
LINES = [
    dict(scene=0, who="yiyi", start=1.10, text="早安呀，太阳都爬进窗子里啦！",
         tone="活泼童真"),
    dict(scene=0, who="bubu", start=5.60, text="嗯，被子还想再抱我一会儿呢。",
         tone="温暖开心"),
    dict(scene=1, who="bubu", start=1.30, text="最后一颗草莓，交给你来放哦。",
         tone="温暖开心"),
    dict(scene=1, who="yiyi", start=5.90, text="看我踮起脚尖，够到啦！",
         tone="活泼童真"),
    dict(scene=2, who="yiyi", start=1.20, text="泡泡别跑，我要抓住你！",
         tone="活泼童真"),
    dict(scene=2, who="bubu", start=5.80, text="跳起来，啪，星星都飞出来啦。",
         tone="温暖开心"),
    dict(scene=3, who="yiyi", start=1.40, text="小船要带着我们的愿望出发啦。",
         tone="活泼童真"),
    dict(scene=3, who="bubu", start=6.00, text="我替你挥挥手，路上要慢慢的。",
         tone="温暖开心"),
    dict(scene=4, who="bubu", start=1.20, text="抓住我的手，这坡有点陡哦。",
         tone="温暖开心"),
    dict(scene=4, who="yiyi", start=5.60, text="滚到草地上，天空都在转圈圈！",
         tone="活泼童真"),
    dict(scene=5, who="yiyi", start=1.40, text="那颗最亮的，是我们的小灯吗？",
         tone="活泼童真"),
    dict(scene=5, who="bubu", start=6.00, text="数到一百，梦里我们再见面。",
         tone="温暖开心"),
]

VOICES = {
    "yiyi": dict(voice="zf_xiaoni", speed=1.06, eq="bright", gain=1.0),
    "bubu": dict(voice="zm_yunxi", speed=0.97, eq="warm", gain=1.0),
}

TITLE = dict(
    main="一二布布 · 能动起来",
    sub="原画切图 · 头身比例不动 · 六幕甜蜜日常",
    small="Arena 版 · 原创对白 / 原创音乐盒",
)

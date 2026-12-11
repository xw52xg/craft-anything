# 新IP单人表情包 · 第二队 — 进度

## 硬约束（重要）
图片生成额度 = **每轮对话 10 张**，超出即报 "limit reached"。
故 60 张原图至少需要 6 轮对话；每轮对话只能完成约 1 个轮次。

## 管线
- 生成 1024² -> raw/r{轮}_{序号}.png
- process.py：内容裁切 -> 铺满 94% 宽/90% 高 -> 4096×4096 PNG
- 有字版：底部白底粉字胶囊标签（霞鹜文楷 Medium），不遮脸
- 总预览：4096×2160，5×2 网格
- build.py 遍历 ROUNDS 出图；build_part.py 可跳过指定序号

## 生成时必须强调
"no text, no letters, no numbers, no symbols" —— 否则模型会画 ? / Z / 感叹号等
装饰符号，无字版必须纯净。

## Drive 文件夹 ID
- 根 新IP单人表情包-第二队: 1kghTeszkQyI5ofqfGd19BFR6_pRy0JFI
- 原片: 1CNJkKN8lH0HB6fO1HZElTsUBJ0YC7lJV  (参考图已上传)
- R1 有字: 1RYe2-RLLUtVLUjKFpozTv1PGzSi_8cV_ | 无字: 1l89VdIz7kOsP_X94_J5BShYqOrWDLbXX
    预览: 1f-fMh6vLcliDtSEDQxHC0WqMob2TJd_g | 合集: 1pJygt25g4hkS7bj-PPPSWsFE9sDjkSv1
- R2 有字: 1UjNenVjB_02nJIT0BjInral9Qsgm9JgK | 无字: 1pWMkiy6ho_WzymfKxso_rACS1lSiIr6N
    预览: 1bACl4InFXKZcKCp0wVAYL8DbNHFU7bl2 | 合集: 1LcQ9L74cx3_V5HWcl88dR5UXTuB8jJIA
- R3 有字: 1AXgyjKjMj97esBuxkg1R3QdbNVJYSPHl | 无字: 1evb-ZZAeTew-szHR3FB25i4nDTFVKMt9
    预览: 1RpGA5Yrg8Eqw4k2BLvwVnjGre-4f2LwK | 合集: 1jw0mrVEcnfR3CVMcIlAj_HsprvZEWO-3

## 状态
- [x] 第一轮：20 张 + 2 预览 + 2 zip 已上传（R1-07 待替换：图里有 Z 字形装饰）
- [~] 第二轮：8/10 场景已出图并上传（01,03,04,05,06,08,09,10）
      - R2-02「思考」原图气泡内有 "?" 字形，需重生成
      - 预览图与合集待 10 张齐后出
- [ ] 第三轮：未开始

## 下一轮待办（按序）
1. 重生成 r1_07（打哈欠，去掉 Z 云朵）、r2_02（思考，不要问号）
2. 重出 r1_07 的 4K 有字/无字并替换 Drive 里旧文件
3. 出 R2 的 4K 图、2 张总预览、2 个 zip 并上传
4. 剩余额度做第三轮

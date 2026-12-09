# -*- coding: utf-8 -*-
"""就 4 处分歧与 ZCode/GLM 逐条讨论，要求它自己判断是否改判，最后给一致结论。"""
import os
import json
import base64
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.expanduser(r"~\.zcode\v2\provider_config.json")
URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"


def get_key():
    cfg = json.load(open(CFG, encoding="utf-8"))
    rules = cfg["config"]["providerConfigRules"]["providerRules"]
    return [r for r in rules if r["providerId"] == "bigmodel-standard-api"][0]["config"]["access"]["apiKey"]


BRIEF = """你上一轮给了 6 道题的判断，其中 4 道我不同意。我们逐条对一遍，你不必迁就我，但每条结论必须给出可核对的依据（图里看到什么、公式怎么算）。最后明确写「一致」或「仍分歧」。

**【第 1 题】你判 D（+ey），我判 B（−ex）。**
你的理由：带正电半圆环在环心处场强沿 +y。
我的质疑：把 q01.png 放大看，半圆弧在 y 轴**右侧**（x>0），两端落在 (0, +a) 与 (0, −a)，向右凸出经过 (a, 0)，也就是**右半圆**，不是下半圆。正电荷在环心产生的场沿「远离电荷」方向：竖直方向上下两半对称抵消，水平分量都指向 −x，合场指向 −x。
请你重新看图，说明你看到的是右半圆还是下半圆，然后改判或坚持。

**【第 12 题】你判 B，我判 A（按内容）。**
φ = 2x²y − 5z，E = −∇φ。
∂φ/∂x = 4xy，∂φ/∂y = 2x²，∂φ/∂z = −5。
在 P(4,3,6)：∇φ = (48, 32, −5)，所以 **E = (−48, −32, +5) = −48e_x − 32e_y + 5e_z**。
你上一轮的写法是「−(48ex + 32ey − 5ez) = ex48 − ey32 + ez5」，这里 **−(48e_x) 应该是 −48e_x，你把负号丢了**。
而 q12B.png 里 B 项是 `e_x48 − e_y32 + e_z5`，e_x 是**正号**，与 −48 不符。
A 项在原卷被页眉压住了一部分，看不到。
请回答：① 你认可 E 的 x 分量是 **−48** 吗？② 如果认可，B 项符号不符，这题还能判 B 吗？该怎么处理（判 A、还是判「题目选项排版有问题」）？

**【第 20 题】你判 A，我判 B。**
q20.png 的答题区是这样标的：
A → D
B → C
C → A
D → B
题干里 4π ε₀ R 是选项 **C**。
我的读法：这个列表是「按钮 → 它对应的原选项」，所以原选项 C 落在按钮 **B**。
你的读法似乎是「原选项 C 显示在按钮 A」，方向反了。
请说明你依据界面哪一处判断方向，然后给结论。

**【第 27 题】你判错，我判对。**
题干：「恒定电场是有散无旋的场。」
你的理由：「∇×E=0、∇·J=0，所以是有旋无散」。
我的质疑：∇·J = 0 是**电流**无散（电荷守恒），不能推出**电场**无散。恒定电场里 ∇×E = 0（无旋），而 ∇·E = ρ/ε 在电极、电源、分界面上不为零（那里有电荷堆积），所以是「有散无旋」。
你把「电流无散」当成「电场无散」了。
请重新判断，并说明若按「均匀导体内部 ∇·E=0」的口径，这题该怎么算。

【输出格式】
每题：我的结论（改判 / 坚持）→ 一句可核对的依据。
最后一行写：**双方一致 / 仍分歧（列出题号）**。
"""


def main():
    imgs = []
    for f in ["q01.png", "q12B.png", "q20.png", "q27.png"]:
        p = os.path.join(HERE, f)
        b = base64.b64encode(open(p, "rb").read()).decode("ascii")
        imgs.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + b}})
    body = {"model": "GLM-4.6V", "max_tokens": 6000, "temperature": 0.1,
            "thinking": {"type": "disabled"},
            "messages": [{"role": "system", "content": "你在与另一位阅卷人讨论电磁场试题。只依据图片和公式作答，被说服就改判，不被说服就坚持并给反证。"},
                         {"role": "user", "content": [{"type": "text", "text": BRIEF}] + imgs}]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"),
                                 headers={"Authorization": "Bearer " + get_key(),
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        d = json.loads(resp.read().decode("utf-8"))
    ch = d["choices"][0]
    print("finish_reason =", ch.get("finish_reason"), "usage =", d.get("usage"))
    ans = ch["message"]["content"]
    open(os.path.join(HERE, "讨论结论.md"), "w", encoding="utf-8").write(ans)
    print(ans)


if __name__ == "__main__":
    main()

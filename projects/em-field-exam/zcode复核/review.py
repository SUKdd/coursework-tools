# -*- coding: utf-8 -*-
"""让 ZCode 配置的 GLM-4.6V 独立复核 6 道争议题（CLI 的 Coding Plan 无额度，走 GUI 自定义 API）。"""
import os
import json
import base64
import glob
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.expanduser(r"~\.zcode\v2\provider_config.json")
URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"


def get_key():
    cfg = json.load(open(CFG, encoding="utf-8"))
    rules = cfg["config"]["providerConfigRules"]["providerRules"]
    return [r for r in rules if r["providerId"] == "bigmodel-standard-api"][0]["config"]["access"]["apiKey"]


BRIEF = """你在独立复核一份《电磁场与电磁波》试卷的答案。两名阅卷人对 6 道题结论不一致，
你不要附和任何一方，只依据我给的截图和电磁场理论自己判断。

一共 5 张图，按顺序是：
1) q01.png —— 第 1 题：半径 a、线电荷密度 ρl 的带正电半圆环，环心在原点，问环心处电场强度方向。
   选项：A +ex / B -ex / C -ey / D +ey。两方分歧：一方选 B，一方选 D。
2) q07.png —— 第 7 题：电位移矢量 D = ε0E + P，真空中 P 值为（ ）。选项 A 正 / B 负 / C 不确定 / D 零。
3) q12B.png —— 第 12 题：φ = 2x²y − 5z，求 P(4,3,6) 处 E。截图只拍到 B 项。
4) q16.png —— 第 16 题：关于极化电荷的描述，哪个正确。两方分歧：一方选 A，一方选 C。
5) q20.png —— 第 20 题：空气中半径 R 的孤立导体球电容量。截图含题干式子和答题区字母映射。
   两方分歧：一方选 B，一方选 D。

另外一题没有截图，文字题：
6) 判断题 27：「恒定电场是有散无旋的场。」一方判「对」，另一方说「依据写反了」。请判断这个命题对错，并说明理由。

输出格式：逐题写「题号 → 结论（选项字母或对/错）→ 一句依据」。
第 1、16、20 题必须明确说哪一方对、为什么，不要含糊。
第 12 题请先算出 E 的表达式，再看 B 项截图是否吻合。
"""


def main():
    imgs = []
    for f in ["q01.png", "q07.png", "q12B.png", "q16.png", "q20.png"]:
        p = os.path.join(HERE, f)
        b = base64.b64encode(open(p, "rb").read()).decode("ascii")
        imgs.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + b}})
    body = {"model": "GLM-4.6V", "max_tokens": 8000, "temperature": 0.1, "thinking": {"type": "disabled"},
            "messages": [{"role": "system", "content": "你是严谨的电磁场课程阅卷人，只看证据，不迎合提问者。"},
                         {"role": "user", "content": [{"type": "text", "text": BRIEF}] + imgs}]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"),
                                 headers={"Authorization": "Bearer " + get_key(),
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        d = json.loads(resp.read().decode("utf-8"))
    ch = d["choices"][0]
    print("finish_reason =", ch.get("finish_reason"), "usage =", d.get("usage"))
    ans = ch["message"]["content"]
    open(os.path.join(HERE, "zcode复核结论.md"), "w", encoding="utf-8").write(ans)
    print(ans)


if __name__ == "__main__":
    main()

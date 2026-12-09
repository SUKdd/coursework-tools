# -*- coding: utf-8 -*-
"""用 ZCode GUI 配置的 GLM 模型做独立反方审查（CLI 的 Coding Plan 套餐 429，改走同一账号自定义 API）。"""
import os
import sys
import json
import base64
import glob
import urllib.request
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.expanduser(r"~\.zcode\v2\provider_config.json")
URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"


def get_key():
    cfg = json.load(open(CFG, encoding="utf-8"))
    rules = cfg["config"]["providerConfigRules"]["providerRules"]
    return [r for r in rules if r["providerId"] == "bigmodel-standard-api"][0]["config"]["access"]["apiKey"]


def read(name):
    p = os.path.join(HERE, name)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def images():
    parts = []
    for f in sorted(glob.glob(os.path.join(HERE, "素材总览_*.jpg"))):
        b = base64.b64encode(open(f, "rb").read()).decode("ascii")
        parts.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}})
    return parts


def call(messages, model="GLM-4.6V", max_tokens=16000):
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0.2}
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"),
                                 headers={"Authorization": "Bearer " + get_key(),
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        d = json.loads(resp.read().decode("utf-8"))
    ch = d["choices"][0]
    print("finish_reason =", ch.get("finish_reason"), "usage =", d.get("usage"), flush=True)
    return ch["message"]["content"]


def build_round1():
    brief = """你是独立的通信原理实验报告审查员。另一方（WorkBuddy）已经给出一份「槽位→素材」映射，
你的任务是挑错，不是附和。请基于下面四份材料和 5 张素材联系表图片独立判断。

图片说明：每张联系表里是小图按时间排列，每张小图上方标了 HHMMSS（拍摄时分秒）。
A=10-14 19点批次(实验1)，B=10-14 20点批次(实验2)，C=10-21(实验3)，
D=10-28(实验4 前半/实验5 后半)，E=11-04(实验6/7/8 混堆)。
黄颜色通道通常是 CH1，青色是 CH2。

【任务】对 37 个槽逐一给出一行判断，表格格式：
槽 | 当前素材(HHMMSS) | 判断(同意/反对/存疑) | 理由(必须引用 PPT 测点名，或指出联系表里该 HHMMSS 的可见波形特征) | 反对时建议素材(HHMMSS)或写「素材缺失」

必须重点挑战这些槽（另一方自己标注为补拍/存疑，别轻易放过）：
1-03(五种码型同屏)、2-04(位同步三路)、3-03(1k/3k/4k 恢复信号)、3-04(占空比三档)、
5-01(2ASK 三测点)、5-03(2FSK 双载频)、5-04(过零检测各点)、6-03(Costas I/Q)、
6-04(正常/倒π)、7-02(自相关与互相关)、8-03(PSK 调制输入输出)、8-05(纠错对照)。

另外必须回答三个问题：
Q1 有没有哪个槽放的是「明显属于另一个实验」的照片？指出槽号和 HHMMSS。
Q2 拼版槽里每块是否都对应占位要求的测点？有没有拿同一测点连拍凑数？
Q3 11-04 是混堆，193240 / 193604 / 193409 被实验6 与实验8 跨实验复用，是否合理？

最后给三段结论：
【必须修改】按优先级列出槽号 + 具体改法
【可接受】槽号列表
【素材无解】槽号 + 缺什么

不要修改任何文件，只输出判断。不要复述材料。
"""
    material = "\n\n".join([
        "===== 材料一：37 处占位原文 =====\n" + read("占位要求.md"),
        "===== 材料二：课件 PPT 测量点/实验内容/步骤 =====\n" + read("PPT测点与步骤.txt"),
        "===== 材料三：当前槽位→素材映射 =====\n" + read("当前映射.md"),
        "===== 材料四：另一方的映射理由（供你辩驳） =====\n" + read("我的映射理由.md"),
    ])
    content = [{"type": "text", "text": brief + "\n\n" + material}]
    content += images()
    return [{"role": "system", "content": "你是严谨、挑剔的实验报告审查员。只依据给定材料判断，不臆测。"},
            {"role": "user", "content": content}]


def main():
    rnd = sys.argv[1] if len(sys.argv) > 1 else "1"
    if rnd == "1":
        msgs = build_round1()
        out = os.path.join(HERE, "round1_反方意见.md")
    elif rnd == "3":
        prior = read("round3_辩论结论.md")
        reply = read("round4_我方回应.md")
        msgs = [{"role": "system", "content":
                 "你是独立审查员，正在与另一方做最后一轮辩论。输出必须是一份从标题到结尾完整的 Markdown 文档，不得中途停止。"},
                {"role": "user", "content": [
                    {"type": "text", "text":
                     "你上一轮的结论：\n" + prior +
                     "\n\n===== 另一方第三回合回应 =====\n" + reply +
                     "\n\n请输出一份**完整的 Markdown 文档**，结构固定如下，每一节都要写完，不许省略、不许中途截断：\n"
                     "# 辩论最终结论\n\n## 一、逐条表态\n"
                     "对回应里的 8 条（6-03、7-02、5-03、3-03、1-03、3-04、8-03、5-01）逐条写「接受 / 仍反对 + 理由」。\n\n"
                     "## 二、Q2 拼版逐槽核查\n逐个点名 1-03、2-04、3-01、3-02、3-03、4-04、5-01、5-03、5-04、6-03、6-04、8-05，\n"
                     "写清每块对应哪个测点、是否有同测点连拍凑数。\n\n"
                     "## 三、Q3 跨实验复用\n明确回答 11-04 混堆里 193604 被实验6 与实验8 共用是否合理。\n\n"
                     "## 四、一致结论\n"
                     "### 必须修改\n表格：槽 | 改法\n### 可接受\n槽号列表\n### 素材无解\n槽号 + 缺什么\n\n"
                     "## 五、最终表态\n用一句话明确写：双方已达成一致 / 双方未达成一致。\n\n"
                     "最后一行必须是：文档结束\n"}
                ]}]
        out = os.path.join(HERE, "round5_一致结论.md")
    else:
        reply = read("round2_我方回应.md")
        prior = read("round1_反方意见.md")
        imgs = []
        for f in sorted(glob.glob(os.path.join(HERE, "争议*_*.jpg"))):
            b = base64.b64encode(open(f, "rb").read()).decode("ascii")
            imgs.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}})
        msgs = [{"role": "system", "content": "你是独立审查员，正在与另一方辩论。只在你被说服时改判，否则坚持并给出反证。必须看附图作答。"},
                {"role": "user", "content": [
                    {"type": "text", "text":
                     "这是你上一轮的意见：\n" + prior +
                     "\n\n===== 另一方的逐条回应 =====\n" + reply +
                     "\n\n附图为 4 张争议放大图（实验2/实验3/实验5/实验6+8），请依据图中可见波形逐条表态："
                     "接受 / 坚持反对（给反证）。不要复述占位文字。最后明确回答：双方是否已达成一致？"
                     "若已一致，输出【一致结论】列出最终要改的槽与改法；若未一致，输出【仍分歧】列出分歧槽和各自理由。"}
                ] + imgs}]
        out = os.path.join(HERE, "round3_辩论结论.md")
    print("calling GLM-4.6V ...", flush=True)
    ans = call(msgs)
    open(out, "w", encoding="utf-8").write(ans)
    print("saved", out, len(ans), "chars")
    print(ans[:1200])


if __name__ == "__main__":
    main()

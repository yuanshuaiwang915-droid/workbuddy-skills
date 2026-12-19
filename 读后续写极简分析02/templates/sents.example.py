# -*- coding: utf-8 -*-
"""配音文本源（手工路线，可选）
一般不必用它 —— `gen_audio.py --from-data data.js` 会直接取范文句配音。
仅在「范文句要按朗读节奏重切」时才手写本文件。

S = { 篇号: {"p1": [第一段逐句], "p2": [第二段逐句]} }
键名自动生成：P{篇号}_P{段号}_{序号两位}  →  P1_P1_01, P2_P2_03 …
"""

S = {
    "1": {
        "p1": [
            "At that moment, Leo made a decision.",
            "Taking a deep breath, Leo stepped out and walked towards the dusty piano.",
        ],
        "p2": [
            "To everyone's surprise, a rough, shaky voice began to sing along to the music.",
            "It was Mister Henderson.",
        ],
    },
    "2": {
        "p1": [
            "Then he walked to the front desk.",
            "Phil nodded, his voice calm but certain.",
        ],
        "p2": [
            "Three days later, Amber received some photos of Otto from Phil on her phone.",
            "Warmth washed over Amber.",
        ],
    },
}

# -*- coding: utf-8 -*-
"""check_section.py <SID> —— 用技能自带的三重校验器检查某节的教学增强数据。
用法：python check_section.py A
"""
import json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
SKILL = Path(r"C:\Users\hyjhs\.workbuddy\skills\english-exam-studio\scripts")
sys.path.insert(0, str(SKILL))
sys.path.insert(0, str(BASE))

import merge_exam
import build as skill_build
from teaching_gate import audit_teaching  # noqa

sid = sys.argv[1]
ex = merge_exam.build_exam(only=[sid])
(BASE / ("work/_check_%s.json" % sid)).write_text(
    json.dumps(ex, ensure_ascii=False, indent=1), encoding="utf-8")

ok = True
try:
    skill_build.validate(ex)
    print("[1/3] build.validate 结构校验：PASS")
except Exception as e:
    ok = False
    print("[1/3] build.validate 结构校验：FAIL\n%s" % e)
try:
    r = skill_build.validate_features(ex, "full")
    print("[2/3] validate_features 功能内容校验：PASS %s" % json.dumps(r["sections"], ensure_ascii=False))
except Exception as e:
    ok = False
    print("[2/3] validate_features 功能内容校验：FAIL\n%s" % e)
try:
    r = audit_teaching(ex, "full")
    print("[3/3] teaching_gate 教学增强校验：PASS %s" % json.dumps(r["counts"], ensure_ascii=False))
except Exception as e:
    ok = False
    print("[3/3] teaching_gate 教学增强校验：FAIL\n%s" % e)
print("RESULT:", "ALL_PASS" if ok else "HAS_FAILURE")

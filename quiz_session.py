#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JLPT N3 問題5 - 抽題與批改腳本

用法：
  python quiz_session.py
      抽取並顯示下一輪 5 題（僅顯示目標單字＋假名、4 個日文選項，不劇透答案）。
  python quiz_session.py --answers 1,2,3,4,5
      批改當前輪次並輸出完整教學解析（依題庫規範格式）。

狀態紀錄：
  session_state.json 記錄已出題 ID、當前輪次題目、作答與批改狀態。
"""

import json
import os
import random
import sys
import codecs

# 強制以 UTF-8 輸出，避免 Windows 命令列 (cp950) 無法顯示日文漢字
sys.stdout = codecs.getwriter("utf-8")(sys.stdout.buffer, "strict")
sys.stderr = codecs.getwriter("utf-8")(sys.stderr.buffer, "strict")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BANK_PATH = os.path.join(BASE_DIR, "jlpt_n3_usage_bank.json")
STATE_PATH = os.path.join(BASE_DIR, "session_state.json")
QUIZ_SIZE = 5


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_bank():
    return load_json(BANK_PATH, [])


def load_state():
    return load_json(STATE_PATH, {
        "used_ids": [],
        "current_quiz_ids": [],
        "current_quiz": [],
        "round": 1,
        "graded": False,
        "answers": {},
    })


def save_state(state):
    save_json(STATE_PATH, state)


def pick_quiz(bank, state):
    """從尚未出現過的題目中抽 QUIZ_SIZE 題；不足則重置 used_ids 後再抽（新一輪）。"""
    used = set(state.get("used_ids", []))
    available = [q for q in bank if q["id"] not in used]
    if len(available) < QUIZ_SIZE:
        # 全部練完一輪，重置題庫並進入新一輪
        used = set()
        available = list(bank)
        state["round"] = state.get("round", 1) + 1
    chosen = random.sample(available, min(QUIZ_SIZE, len(available)))
    chosen.sort(key=lambda q: q["id"])
    ids = [q["id"] for q in chosen]
    state["used_ids"] = list(used | set(ids))
    state["current_quiz_ids"] = ids
    state["current_quiz"] = chosen
    state["graded"] = False
    state["answers"] = {}
    save_state(state)
    return chosen


def get_current_quiz(bank, state):
    if state.get("current_quiz"):
        return state["current_quiz"]
    id_map = {q["id"]: q for q in bank}
    ids = state.get("current_quiz_ids", [])
    return [id_map[i] for i in ids if i in id_map]


def display_quiz(quiz):
    print("=" * 60)
    print("JLPT N3 問題5（用法） - 本輪練習題（共 {} 題）".format(len(quiz)))
    print("請作答：每題輸入 1~4 的選項號碼，5 題用逗號分隔，例如：1,2,3,4,5")
    print("=" * 60)
    for i, q in enumerate(quiz, 1):
        print("\n--- 第 {} 題 ---".format(i))
        print("目標單字：{}（{}）｜{}".format(q["target"], q["reading"], q["pos"]))
        for j, opt in enumerate(q["options"], 1):
            print("  {}. {}".format(j, opt["sentence"]))
    print("\n提示：作答後請以 ``--answers 1,2,3,4,5`` 形式提交，即會進行批改與完整解析。")


def format_grade(bank, quiz, answers):
    lines = []
    lines.append("=" * 60)
    lines.append("批改結果與完整解析")
    lines.append("=" * 60)
    correct_count = 0
    for i, q in enumerate(quiz, 1):
        user_ans = answers.get(i)
        correct_idx = q["correct_index"]
        correct_letter = str(correct_idx + 1)
        is_correct = (user_ans == correct_letter)
        if is_correct:
            correct_count += 1
            mark = "⭕ 正確"
        else:
            mark = "❌ 錯誤"
        lines.append("\n" + "=" * 60)
        lines.append("【第 {} 題】目標單字：{}（{}）｜{}｜你的答案：{} / 正確答案：{}（{}）".format(
            i, q["target"], q["reading"], q["pos"],
            user_ans if user_ans else "(未作答)", correct_letter, mark))
        lines.append("\n📖 單字與文法核心用法解析：")
        lines.append("  " + q["core_explanation"])
        lines.append("\n📝 全選項逐句解析：")
        expls = q.get("option_explanations", [])
        for j, opt in enumerate(q["options"], 1):
            is_answer = (j - 1 == correct_idx)
            expl = expls[j - 1] if j - 1 < len(expls) else {}
            judge = expl.get("judgment", "⭕ 正確" if is_answer else "❌ 錯誤")
            reason = expl.get("reason", "")
            lines.append("\n  選項 {}：{}".format(j, opt["sentence"]))
            lines.append("    * 假名標註：{}".format(opt["sentence_reading"]))
            lines.append("    * 中文翻譯：{}".format(opt["translation"]))
            lines.append("    * 解析：【{}】{}".format(judge, reason))
            if not is_answer:
                correct_sentence = q["options"][correct_idx]["sentence"]
                if "應改用" not in reason and "正確表達" not in reason:
                    lines.append("      正確表達應為：「{}」。".format(correct_sentence))
    lines.append("\n" + "=" * 60)
    lines.append("本輪得分：{}/{}".format(correct_count, len(quiz)))
    lines.append("=" * 60)
    return "\n".join(lines)


def main():
    bank = load_bank()
    state = load_state()
    args = sys.argv[1:]

    if "--answers" in args:
        idx = args.index("--answers")
        ans_str = args[idx + 1] if idx + 1 < len(args) else ""
        answers = {}
        parts = [p.strip() for p in ans_str.split(",") if p.strip()]
        for i, p in enumerate(parts, 1):
            if i <= QUIZ_SIZE:
                answers[i] = p
        quiz = get_current_quiz(bank, state)
        if not quiz:
            print("目前沒有未批改的題目，請先執行不帶參數的命令抽取題目。")
            return
        state["answers"] = answers
        state["graded"] = True
        save_state(state)
        print(format_grade(bank, quiz, answers))
        used = set(state.get("used_ids", []))
        remaining = [q for q in bank if q["id"] not in used]
        if remaining:
            print("\n尚有 {} 題未練習。再次執行本腳本即可抽取新的 5 題（不重複）。".format(len(remaining)))
        else:
            print("\n全部題目已練習完一輪！再次執行將重置題庫並開始新一輪。")
        return

    # 預設：抽取並顯示題目（不含答案）
    quiz = pick_quiz(bank, state)
    display_quiz(quiz)


if __name__ == "__main__":
    main()
